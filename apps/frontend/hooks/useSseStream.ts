"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { authenticatedFetch } from "@/services/authClient";
import { StreamEventSchema, type StreamEvent } from "@/types/workflow";

const MAX_RECONNECTS = 4;
const CLOSED_STATUSES = new Set(["completed", "failed", "cancelled", "awaiting_hitl"]);

function backoff(delay: number, signal: AbortSignal): Promise<boolean> {
  return new Promise((resolve) => {
    if (signal.aborted) { resolve(false); return; }
    const finish = (ready: boolean) => {
      clearTimeout(timer);
      signal.removeEventListener("abort", onAbort);
      resolve(ready);
    };
    const onAbort = () => finish(false);
    const timer = setTimeout(() => finish(true), delay);
    signal.addEventListener("abort", onAbort, { once: true });
  });
}

interface UseSseStreamReturn {
  events: StreamEvent[];
  isStreaming: boolean;
  error: string | null;
  startStream: (jobId: string, options?: { resetCursor?: boolean }) => Promise<void>;
  stopStream: () => void;
}

/** Authenticated POST streaming; bounded retries share one job-scoped in-memory cursor. */
export function useSseStream(): UseSseStreamReturn {
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);
  const streamJobRef = useRef<string | null>(null);
  const cursorRef = useRef<string | null>(null);
  const receivedRef = useRef<Set<string>>(new Set());

  const stopStream = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setIsStreaming(false);
  }, []);

  useEffect(() => () => {
    abortRef.current?.abort();
    abortRef.current = null;
    streamJobRef.current = null;
    cursorRef.current = null;
    receivedRef.current.clear();
  }, []);

  const startStream = useCallback(
    async (jobId: string, options?: { resetCursor?: boolean }) => {
      stopStream();
      if (streamJobRef.current !== jobId || options?.resetCursor) {
        streamJobRef.current = jobId;
        cursorRef.current = null;
        receivedRef.current.clear();
        setEvents([]);
      }
      setError(null);
      setIsStreaming(true);
      const controller = new AbortController();
      abortRef.current = controller;
      const current = () => abortRef.current === controller && !controller.signal.aborted;

      try {
        for (let retry = 0; retry <= MAX_RECONNECTS && current(); retry++) {
          const connection = new AbortController();
          const abortConnection = () => connection.abort();
          controller.signal.addEventListener("abort", abortConnection, { once: true });
          const deadline = setTimeout(abortConnection, 65_000);
          let reader: ReadableStreamDefaultReader<Uint8Array> | undefined;
          let drainedStatus: string | null = null;
          try {
            const response = await authenticatedFetch(
              "/api/v1/workflows/jobs/" + encodeURIComponent(jobId) + "/stream",
              {
                method: "POST",
                headers: {
                  Accept: "text/event-stream",
                  ...(cursorRef.current ? { "Last-Event-ID": cursorRef.current } : {}),
                },
                signal: connection.signal,
              }
            );
            if (!current()) return;
            if (response.status >= 400 && response.status < 500 && ![408, 429].includes(response.status)) {
              setError("Stream access or cursor is invalid (" + response.status + "). Refresh job status; reset history explicitly if needed.");
              return;
            }
            if (!response.ok || !response.body) throw new Error("Stream unavailable");
            reader = response.body.getReader();
            const decoder = new TextDecoder("utf-8");
            let buffer = "";
            while (current()) {
              const { done, value } = await reader.read();
              if (done) break;
              buffer = (buffer + decoder.decode(value, { stream: true })).replace(/\r\n/g, "\n");
              const frames = buffer.split("\n\n");
              buffer = frames.pop() ?? "";
              for (const frame of frames) {
                const drained = frame.match(/^: workflow-drained=([a-z_]+)$/m)?.[1];
                if (drained && CLOSED_STATUSES.has(drained)) drainedStatus = drained;
                const data = frame.split("\n").filter((line) => line.startsWith("data:")).map((line) => line.slice(5).trimStart());
                if (!data.length) continue;
                const parsed = StreamEventSchema.safeParse(JSON.parse(data.join("\n")));
                if (!parsed.success || parsed.data.job_id !== jobId) throw new Error("Invalid stream data");
                if (!current()) return;
                if (!receivedRef.current.has(parsed.data.event_id)) {
                  receivedRef.current.add(parsed.data.event_id);
                  cursorRef.current = parsed.data.event_id;
                  setEvents((previous) => [...previous, parsed.data]);
                }
              }
            }
            if (drainedStatus) return;
          } catch {
            if (!current()) return;
          } finally {
            clearTimeout(deadline);
            connection.abort();
            controller.signal.removeEventListener("abort", abortConnection);
            if (reader && typeof reader.cancel === "function") {
              try { await reader.cancel(); } catch { /* connection already closed */ }
            }
          }
          if (!current()) return;
          if (retry === MAX_RECONNECTS) {
            setError("Stream paused after repeated disconnects. Reconnect or refresh job status.");
            return;
          }
          if (!await backoff(Math.min(4000, 500 * 2 ** retry), controller.signal)) return;
        }
      } finally {
        if (abortRef.current === controller) setIsStreaming(false);
      }
    },
    [stopStream]
  );

  return { events, isStreaming, error, startStream, stopStream };
}
