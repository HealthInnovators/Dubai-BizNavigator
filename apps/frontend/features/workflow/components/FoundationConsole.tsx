"use client";

import { useState } from "react";
import { Activity, Play, RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useSseStream } from "@/hooks/useSseStream";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";
import { enqueueWorkflowJob, fetchBackendHealth } from "@/services/apiClient";
import type { HealthResponse, WorkflowJobResponse } from "@/types/workflow";

export function FoundationConsole() {
  const { activeWorkspace } = useActiveWorkspace();
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [activeJob, setActiveJob] = useState<WorkflowJobResponse | null>(null);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const { events, isStreaming, error: streamError, startStream } = useSseStream();

  async function handleCheckHealth() {
    setStatusError(null);
    setIsLoading(true);
    try {
      const data = await fetchBackendHealth();
      setHealth(data);
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : "Health check failed");
    } finally {
      setIsLoading(false);
    }
  }

  async function handleRunFoundationJob() {
    if (!activeWorkspace) {
      setStatusError("Select an authorized workspace before starting a workflow.");
      return;
    }
    setStatusError(null);
    setIsLoading(true);
    try {
      const sessionId = `sess_${Date.now()}`;
      const job = await enqueueWorkflowJob(sessionId, activeWorkspace.id);
      setActiveJob(job);
      await startStream(job.job_id);
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : "Failed to run workflow job");
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="grid gap-6 md:grid-cols-2">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-5 w-5 text-primary" />
            Backend Health &amp; Execution Engine
          </CardTitle>
          <CardDescription>
            Verify versioned FastAPI endpoints and decoupled async SSE execution.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-3">
            <Button onClick={handleCheckHealth} disabled={isLoading} variant="outline">
              <RefreshCw className="mr-2 h-4 w-4" />
              Check /api/v1/health
            </Button>
            <Button onClick={handleRunFoundationJob} disabled={isLoading || isStreaming}>
              <Play className="mr-2 h-4 w-4" />
              Enqueue Diagnostic Job (SSE)
            </Button>
          </div>

          {health && (
            <div className="rounded-md border border-border bg-muted/30 p-3 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-semibold">{health.app}</span>
                <Badge>{health.status}</Badge>
              </div>
              <p className="text-muted-foreground">
                Environment: {health.environment} &bull; Version: {health.version}
              </p>
            </div>
          )}

          {activeJob && (
            <div className="rounded-md border border-border bg-muted/30 p-3 text-xs space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-mono">{activeJob.job_id}</span>
                <Badge variant="secondary">{activeJob.status}</Badge>
              </div>
              <p className="text-muted-foreground">{activeJob.message}</p>
            </div>
          )}

          {(statusError ?? streamError) && (
            <p className="text-xs text-red-400">{statusError ?? streamError}</p>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Real-Time SSE Event Stream</CardTitle>
          <CardDescription>
            Consumed over POST /api/v1/workflows/jobs/&#123;id&#125;/stream via ReadableStream.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {events.length === 0 ? (
            <p className="text-xs text-muted-foreground">
              No stream events yet. Trigger a diagnostic job to verify background SSE streaming.
            </p>
          ) : (
            <ul className="space-y-2 text-xs">
              {events.map((evt) => (
                <li
                  key={evt.event_id}
                  className="rounded-md border border-border bg-muted/20 p-2.5 space-y-1"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-semibold text-primary">{evt.event_type}</span>
                    <Badge variant="outline">{evt.status}</Badge>
                  </div>
                  <p className="text-muted-foreground">{evt.message}</p>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
