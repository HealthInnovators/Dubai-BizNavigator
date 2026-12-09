"use client";

import { useState } from "react";
import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Activity, Bot, RefreshCw } from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchAuditLogs } from "@/services/authClient";
import { fetchWorkflowSessionState, listWorkflowJobs } from "@/services/bizClient";
import type { WorkflowSessionState } from "@/types/platform";

export default function ExecutionsPage() {
  const [selectedState, setSelectedState] = useState<WorkflowSessionState | null>(null);
  const [inspectError, setInspectError] = useState<string | null>(null);

  const jobsQuery = useQuery({
    queryKey: ["workflow-jobs"],
    queryFn: listWorkflowJobs,
  });

  const auditQuery = useQuery({
    queryKey: ["tenant-audit-logs"],
    queryFn: () => fetchAuditLogs(25),
  });

  async function handleInspectSession(sessionId: string) {
    setInspectError(null);
    try {
      const state = await fetchWorkflowSessionState(sessionId);
      setSelectedState(state);
    } catch (err) {
      setInspectError(err instanceof Error ? err.message : "Unable to load session state");
    }
  }

  return (
    <DashboardShell
      title="Agent Execution History & Audit Trail"
      description="Inspect persisted multi-agent workflow jobs, trace IDs, LangGraph checkpoint states, and security audit logs."
      actions={
        <div className="flex gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={() => {
              jobsQuery.refetch();
              auditQuery.refetch();
            }}
            className="gap-1.5"
          >
            <RefreshCw className="h-4 w-4" />
            Refresh
          </Button>
          <Link href="/agent-workspace">
            <Button size="sm" className="gap-1.5">
              <Bot className="h-4 w-4" />
              New Agent Run
            </Button>
          </Link>
        </div>
      }
    >
      <div className="space-y-6">
        {inspectError ? <Alert variant="destructive">{inspectError}</Alert> : null}

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2 text-base">
              <Activity className="h-4 w-4 text-primary" />
              Multi-Agent Workflow Jobs
            </CardTitle>
            <CardDescription>
              Real background execution records scoped to your authenticated organization.
            </CardDescription>
          </CardHeader>
          <CardContent className="overflow-x-auto">
            {(jobsQuery.data ?? []).length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No agent workflow runs recorded yet. Launch one from the AI Agent Workspace.
              </p>
            ) : (
              <table className="w-full min-w-[740px] text-left text-xs">
                <thead className="border-b border-border text-muted-foreground">
                  <tr>
                    <th className="py-2 pr-4 font-semibold">Workflow</th>
                    <th className="py-2 pr-4 font-semibold">Status</th>
                    <th className="py-2 pr-4 font-semibold">Session / Trace ID</th>
                    <th className="py-2 pr-4 font-semibold">Message</th>
                    <th className="py-2 pr-4 font-semibold">Updated</th>
                    <th className="py-2 pr-4 font-semibold">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {(jobsQuery.data ?? []).map((job) => (
                    <tr key={job.job_id}>
                      <td className="py-2.5 pr-4 font-semibold">{job.workflow_type}</td>
                      <td className="py-2.5 pr-4">
                        <Badge variant="outline">{job.status}</Badge>
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-[11px] text-muted-foreground">
                        {job.session_id.slice(0, 12)}...
                      </td>
                      <td className="py-2.5 pr-4 text-muted-foreground">{job.message}</td>
                      <td className="py-2.5 pr-4 text-muted-foreground">
                        {new Date(job.updated_at).toLocaleString()}
                      </td>
                      <td className="py-2.5 pr-4">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => handleInspectSession(job.session_id)}
                        >
                          Inspect State
                        </Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </CardContent>
        </Card>

        {selectedState ? (
          <Card className="border-primary/40">
            <CardHeader>
              <CardTitle className="text-base">
                Checkpoint Snapshot: {selectedState.session_id}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <pre className="max-h-72 overflow-auto rounded-md border border-border bg-muted/20 p-3 font-mono text-xs">
                {JSON.stringify(selectedState, null, 2)}
              </pre>
            </CardContent>
          </Card>
        ) : null}

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Organization Security & Activity Audit Log</CardTitle>
          </CardHeader>
          <CardContent className="space-y-2 text-xs">
            {(auditQuery.data ?? []).length === 0 ? (
              <p className="text-muted-foreground">No audit events recorded yet.</p>
            ) : (
              (auditQuery.data ?? []).map((log) => (
                <div
                  key={log.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-md border border-border px-3 py-2"
                >
                  <div>
                    <span className="font-semibold text-primary">{log.action}</span> ·{" "}
                    <span>{log.resource_type}</span>
                  </div>
                  <span className="text-muted-foreground">
                    {new Date(log.created_at).toLocaleString()}
                  </span>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </DashboardShell>
  );
}
