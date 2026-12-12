"use client";

import { useCallback, useRef, useState } from "react";
import { authenticatedFetch } from "@/services/authClient";
import { StreamEventSchema, type StreamEvent } from "@/types/workflow";

interface UseSseStreamReturn {
  events: StreamEvent[];
  isStreaming: boolean;
  error: string | null;
  startStream: (jobId: string) => Promise<void>;
  stopStream: () => void;
}

/**
 * React hook consuming FastAPI POST SSE endpoints via fetch() + ReadableStream,
 * supporting custom auth/tenant headers without EventSource GET restrictions.
 */
export function useSseStream(): UseSseStreamReturn {
  const [events, setEvents] = useState<StreamEvent[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const stopStream = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setIsStreaming(false);
  }, []);

  const startStream = useCallback(
    async (jobId: string) => {
      stopStream();
      setEvents([]);
      setError(null);
      setIsStreaming(true);

      const controller = new AbortController();
      abortRef.current = controller;

      try {
        const response = await authenticatedFetch(
          `/api/v1/workflows/jobs/${encodeURIComponent(jobId)}/stream`,
          {
            method: "POST",
            headers: {
              Accept: "text/event-stream",
            },
            signal: controller.signal,
          }
        );

        if (!response.ok || !response.body) {
          throw new Error(`SSE stream failed (${response.status})`);
        }

        const reader = response.body.getReader();
        const decoder = new TextDecoder("utf-8");
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const frames = buffer.split("\n\n");
          buffer = frames.pop() ?? "";

          for (const frame of frames) {
            if (!frame.trim()) continue;
            const dataLines = frame
              .split("\n")
              .filter((line) => line.startsWith("data: "))
              .map((line) => line.slice(6));
            if (dataLines.length === 0) continue;

            const parsed = StreamEventSchema.safeParse(JSON.parse(dataLines.join("")));
            if (parsed.success) {
              setEvents((prev) => [...prev, parsed.data]);
            }
          }
        }
      } catch (err) {
        if (err instanceof Error && err.name !== "AbortError") {
          setError(err.message);
        }
      } finally {
        setIsStreaming(false);
      }
    },
    [stopStream]
  );

  return { events, isStreaming, error, startStream, stopStream };
}
