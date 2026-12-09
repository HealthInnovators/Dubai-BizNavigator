"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  ArrowRight,
  Bot,
  Building2,
  FileCheck2,
  Landmark,
  Scale,
  ShieldCheck,
} from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { WorkspaceSelectorBanner } from "@/components/workspace/WorkspaceSelectorBanner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";
import { useAuth } from "@/hooks/useAuth";
import {
  fetchBusinessIntake,
  fetchComplianceCalendar,
  fetchObservabilityMetrics,
  listRegulatoryAlerts,
  listWorkflowJobs,
} from "@/services/bizClient";

export default function DashboardPage() {
  const { principal } = useAuth();
  const {
    workspaces,
    activeWorkspace,
    selectWorkspace,
    isLoading: workspacesLoading,
    error: workspacesError,
  } = useActiveWorkspace();

  const metricsQuery = useQuery({
    queryKey: ["observability-metrics"],
    queryFn: fetchObservabilityMetrics,
    enabled: Boolean(principal),
  });

  const jobsQuery = useQuery({
    queryKey: ["workflow-jobs"],
    queryFn: listWorkflowJobs,
    enabled: Boolean(principal),
  });

  const alertsQuery = useQuery({
    queryKey: ["regulatory-alerts", activeWorkspace?.id],
    queryFn: () => listRegulatoryAlerts(activeWorkspace?.id),
    enabled: Boolean(principal),
  });

  const intakeQuery = useQuery({
    queryKey: ["intake", activeWorkspace?.id],
    queryFn: () => fetchBusinessIntake(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
  });

  const calendarQuery = useQuery({
    queryKey: ["compliance-calendar", activeWorkspace?.id],
    queryFn: () => fetchComplianceCalendar(activeWorkspace!.id),
    enabled: Boolean(activeWorkspace?.id),
  });

  const openAlerts = (alertsQuery.data ?? []).filter((a) => a.review_status !== "dismissed");
  const jobs = jobsQuery.data ?? [];
  const benchmarks = (metricsQuery.data?.target_benchmarks ?? {}) as Record<string, unknown>;

  return (
    <DashboardShell
      title="Executive Overview"
      description="Monitor business workspaces, licensing readiness, active regulatory alerts, and multi-agent workflows."
    >
      <div className="space-y-6">
        <WorkspaceSelectorBanner
          workspaces={workspaces}
          activeWorkspace={activeWorkspace}
          onSelect={selectWorkspace}
          isLoading={workspacesLoading}
          error={workspacesError}
        />

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Active Workspaces
              </CardTitle>
              <Building2 className="h-4 w-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{workspaces.length}</div>
              <p className="mt-1 text-xs text-muted-foreground">
                Tenant-isolated business setup tracks
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Profile Completeness
              </CardTitle>
              <Scale className="h-4 w-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {activeWorkspace ? `${intakeQuery.data?.completion_percentage ?? 0}%` : "--"}
              </div>
              <p className="mt-1 text-xs text-muted-foreground">
                {intakeQuery.data?.is_complete
                  ? "Ready for scoring and dossier prep"
                  : "Complete the 9-step business profile"}
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Workflow Executions
              </CardTitle>
              <Activity className="h-4 w-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{jobs.length}</div>
              <p className="mt-1 text-xs text-muted-foreground">
                {jobs.filter((j) => j.status === "awaiting_hitl").length} awaiting HITL approval
              </p>
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Regulatory Alerts & Deadlines
              </CardTitle>
              <AlertTriangle className="h-4 w-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {openAlerts.length} / {(calendarQuery.data ?? []).length}
              </div>
              <p className="mt-1 text-xs text-muted-foreground">
                Active portal alerts / calendar items
              </p>
            </CardContent>
          </Card>
        </div>

        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Launch & Navigate Core Workflows</CardTitle>
              <CardDescription>
                Move step-by-step from founder discovery to licensing approval, KYC dossier export,
                banking prep, and tax compliance.
              </CardDescription>
            </CardHeader>
            <CardContent className="grid gap-3 sm:grid-cols-2">
              <Link
                href="/agent-workspace"
                className="flex items-start justify-between rounded-lg border border-primary/30 bg-primary/5 p-4 transition hover:border-primary"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 font-semibold text-primary">
                    <Bot className="h-4 w-4" />
                    AI Agent Workspace
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Stream live multi-agent orchestration, sources, artifacts, and HITL gates.
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 text-primary" />
              </Link>

              <Link
                href={
                  activeWorkspace ? `/workspaces/${activeWorkspace.id}/profile` : "/workspaces/new"
                }
                className="flex items-start justify-between rounded-lg border border-border p-4 transition hover:border-primary/40"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 font-semibold">
                    <Building2 className="h-4 w-4 text-primary" />
                    Business Profile Wizard
                  </div>
                  <p className="text-xs text-muted-foreground">
                    9-step intake with save & resume across shareholding, budget, and markets.
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 text-muted-foreground" />
              </Link>

              <Link
                href="/licensing"
                className="flex items-start justify-between rounded-lg border border-border p-4 transition hover:border-primary/40"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 font-semibold">
                    <Scale className="h-4 w-4 text-primary" />
                    Licensing & Jurisdictions
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Compare Dubai Mainland DET vs Free Zones across 11 weighted criteria.
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 text-muted-foreground" />
              </Link>

              <Link
                href="/registration"
                className="flex items-start justify-between rounded-lg border border-border p-4 transition hover:border-primary/40"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 font-semibold">
                    <FileCheck2 className="h-4 w-4 text-primary" />
                    Registration Dossier
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Upload passports, verify zero-inference extraction, and export DOCX/PDF packs.
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 text-muted-foreground" />
              </Link>

              <Link
                href="/banking"
                className="flex items-start justify-between rounded-lg border border-border p-4 transition hover:border-primary/40"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 font-semibold">
                    <Landmark className="h-4 w-4 text-primary" />
                    Banking & Business Plan
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Edit 12-month financial assumptions and export a 17-section PDF plan.
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 text-muted-foreground" />
              </Link>

              <Link
                href="/compliance"
                className="flex items-start justify-between rounded-lg border border-border p-4 transition hover:border-primary/40"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2 font-semibold">
                    <ShieldCheck className="h-4 w-4 text-primary" />
                    UAE Tax & Compliance
                  </div>
                  <p className="text-xs text-muted-foreground">
                    Assess Corporate Tax, VAT thresholds, UBO, AML/KYC, ESR, and calendar deadlines.
                  </p>
                </div>
                <ArrowRight className="h-4 w-4 text-muted-foreground" />
              </Link>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Platform Telemetry</CardTitle>
                <Badge variant="outline">
                  {metricsQuery.data?.langfuse_enabled ? "Langfuse Active" : "Local Telemetry"}
                </Badge>
              </div>
              <CardDescription>
                Configured evaluation benchmarks and recent execution queue.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4 text-xs">
              <div className="space-y-2 rounded-lg border border-border bg-muted/20 p-3">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Target Licensing Accuracy</span>
                  <span className="font-semibold">
                    {benchmarks.licensing_recommendation_accuracy_min
                      ? `${Number(benchmarks.licensing_recommendation_accuracy_min) * 100}%`
                      : "95%"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Target Subagent Completion</span>
                  <span className="font-semibold">
                    {benchmarks.subagent_task_completion_min
                      ? `${Number(benchmarks.subagent_task_completion_min) * 100}%`
                      : "98%"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Max Unsupported Citation Rate</span>
                  <span className="font-semibold">
                    {benchmarks.unsupported_citation_rate_max
                      ? `${Number(benchmarks.unsupported_citation_rate_max) * 100}%`
                      : "1%"}
                  </span>
                </div>
                <p className="pt-1 text-[11px] text-muted-foreground">
                  {String(
                    benchmarks.note ??
                      "Configured target evaluation benchmarks, not claimed live metrics."
                  )}
                </p>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold">Recent Workflow Runs</span>
                  <Link href="/executions" className="text-primary hover:underline">
                    View all
                  </Link>
                </div>
                {jobs.length === 0 ? (
                  <p className="text-muted-foreground">
                    No multi-agent runs yet. Start one in AI Agent Workspace.
                  </p>
                ) : (
                  jobs.slice(0, 3).map((job) => (
                    <div
                      key={job.job_id}
                      className="flex items-center justify-between rounded-md border border-border px-2.5 py-2"
                    >
                      <div className="truncate pr-2">
                        <div className="font-medium">{job.workflow_type}</div>
                        <div className="truncate text-[11px] text-muted-foreground">
                          {job.message}
                        </div>
                      </div>
                      <Badge variant="secondary">{job.status}</Badge>
                    </div>
                  ))
                )}
              </div>

              <Link href="/agent-workspace">
                <Button size="sm" variant="outline" className="w-full">
                  Open AI Agent Workspace
                </Button>
              </Link>
            </CardContent>
          </Card>
        </div>
      </div>
    </DashboardShell>
  );
}
