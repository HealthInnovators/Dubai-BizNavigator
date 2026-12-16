"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  Bot,
  CheckCircle2,
  Clock,
  ExternalLink,
  FileText,
  Loader2,
  PauseCircle,
  Play,
  ShieldAlert,
  Sparkles,
  StopCircle,
  XCircle,
} from "lucide-react";
import { DashboardShell } from "@/components/layout/DashboardShell";
import { WorkspaceSelectorBanner } from "@/components/workspace/WorkspaceSelectorBanner";
import { Alert } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useActiveWorkspace } from "@/hooks/useActiveWorkspace";
import { useSseStream } from "@/hooks/useSseStream";
import {
  cancelWorkflowSession,
  createSetupWorkflowJob,
  fetchWorkflowSessionState,
  listWorkflowJobs,
  runTechStartupDemoWorkflow,
  submitWorkflowHitlDecision,
} from "@/services/bizClient";
import type { WorkflowSessionState } from "@/types/platform";
import type { StreamEvent, WorkflowJobResponse } from "@/types/workflow";

type AgentDisplayState = "Pending" | "Running" | "Completed" | "Failed" | "Waiting for approval";

interface SpecialistNode {
  key: string;
  label: string;
  role: string;
}

const SPECIALISTS: SpecialistNode[] = [
  {
    key: "licensing_strategist",
    label: "Licensing Strategist",
    role: "Mainland DET vs Free Zone evaluation & 11-criterion scoring",
  },
  {
    key: "regulatory_researcher",
    label: "Regulatory Researcher",
    role: "Official UAE portal search, verification & pgvector citations",
  },
  {
    key: "form_automation",
    label: "Form Automation Agent",
    role: "Zero-inference extraction, trade name & MOA preparation",
  },
  {
    key: "banking_readiness",
    label: "Banking Readiness Agent",
    role: "13-category KYB/KYC check, 12-month financials & business plan",
  },
  {
    key: "compliance_auditor",
    label: "Compliance Auditor",
    role: "UAE Corporate Tax, 5% VAT thresholds, UBO, AML/KYC & calendar",
  },
];

function stateBadge(state: AgentDisplayState) {
  switch (state) {
    case "Completed":
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs font-medium text-emerald-300">
          <CheckCircle2 className="h-3 w-3" />
          Completed
        </span>
      );
    case "Running":
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-sky-500/15 px-2.5 py-0.5 text-xs font-medium text-sky-300">
          <Loader2 className="h-3 w-3 animate-spin" />
          Running
        </span>
      );
    case "Waiting for approval":
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-amber-500/15 px-2.5 py-0.5 text-xs font-medium text-amber-300">
          <PauseCircle className="h-3 w-3" />
          Waiting for approval
        </span>
      );
    case "Failed":
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-red-500/15 px-2.5 py-0.5 text-xs font-medium text-red-300">
          <XCircle className="h-3 w-3" />
          Failed
        </span>
      );
    default:
      return (
        <span className="inline-flex items-center gap-1 rounded-full bg-muted px-2.5 py-0.5 text-xs font-medium text-muted-foreground">
          <Clock className="h-3 w-3" />
          Pending
        </span>
      );
  }
}

function normalizeNodeState(raw?: string): AgentDisplayState {
  if (!raw) return "Pending";
  const lower = raw.toLowerCase();
  if (lower.includes("fail") || lower.includes("error")) return "Failed";
  if (lower.includes("wait") || lower.includes("hitl") || lower.includes("approval")) {
    return "Waiting for approval";
  }
  if (lower.includes("complete") || lower.includes("done") || lower.includes("pass")) {
    return "Completed";
  }
  if (lower.includes("run") || lower.includes("progress") || lower.includes("start")) {
    return "Running";
  }
  return "Pending";
}

function deriveNodeStates(
  activeJob: WorkflowJobResponse | null,
  sessionState: WorkflowSessionState | null,
  events: StreamEvent[]
): { orchestrator: AgentDisplayState; children: Record<string, AgentDisplayState> } {
  const children: Record<string, AgentDisplayState> = {};
  for (const spec of SPECIALISTS) {
    children[spec.key] = "Pending";
  }

  if (sessionState?.subagent_states) {
    for (const spec of SPECIALISTS) {
      const fromSession = sessionState.subagent_states[spec.key];
      if (fromSession) {
        children[spec.key] = normalizeNodeState(fromSession);
      }
    }
  }

  for (const evt of events) {
    const agentKey = String(evt.data?.agent ?? evt.data?.subagent ?? "").toLowerCase();
    for (const spec of SPECIALISTS) {
      if (agentKey && (agentKey.includes(spec.key) || spec.key.includes(agentKey))) {
        children[spec.key] = normalizeNodeState(
          String(evt.data?.agent_state ?? evt.event_type ?? evt.status)
        );
      }
    }
  }

  if (sessionState) {
    if (sessionState.licensing_recommendation) children["licensing-strategist"] = "Completed";
    if (sessionState.regulatory_research) children["regulatory-researcher"] = "Completed";
    if (sessionState.registration_payload) children["form-automation-agent"] = "Completed";
    if (sessionState.banking_readiness) children["banking-readiness-agent"] = "Completed";
    if (sessionState.audit_report) children["compliance-auditor"] = "Completed";
  }

  let orchestrator: AgentDisplayState = "Pending";
  const phase = sessionState?.phase?.toUpperCase();
  const latestStatus = events[events.length - 1]?.status ?? activeJob?.status;
  if (phase === "COMPLETED" || latestStatus === "completed") {
    orchestrator = "Completed";
  } else if (
    phase === "FAILED" ||
    phase === "CANCELLED" ||
    latestStatus === "failed" ||
    latestStatus === "cancelled"
  ) {
    orchestrator = "Failed";
  } else if (
    phase === "HITL_GATE_1" ||
    phase === "HITL_GATE_2" ||
    latestStatus === "awaiting_hitl" ||
    sessionState?.waiting_for_approval
  ) {
    orchestrator = "Waiting for approval";
  } else if (latestStatus === "running" || latestStatus === "queued") {
    orchestrator = "Running";
  }

  return { orchestrator, children };
}

export default function AgentWorkspacePage() {
  const {
    workspaces,
    activeWorkspace,
    selectWorkspace,
    isLoading: wsLoading,
    error: wsError,
  } = useActiveWorkspace();
  const sse = useSseStream();

  const [prompt, setPrompt] = useState(
    "Analyze Mainland DET vs Free Zone licensing for a B2B cloud software startup serving UAE and GCC enterprise customers, run regulatory checks, prepare registration dossier, banking projections, and tax compliance obligations."
  );
  const [companyName, setCompanyName] = useState("");
  const [industrySector, setIndustrySector] = useState("B2B SaaS / Cloud Software");
  const [revenueModel, setRevenueModel] = useState("B2B");
  const [uaeLocalMarket, setUaeLocalMarket] = useState("no");
  const [budgetAed, setBudgetAed] = useState("35000");

  const [activeJob, setActiveJob] = useState<WorkflowJobResponse | null>(null);
  const [sessionState, setSessionState] = useState<WorkflowSessionState | null>(null);
  const [demoResult, setDemoResult] = useState<Record<string, unknown> | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  // HITL state
  const [reviewerNotes, setReviewerNotes] = useState("");
  const [overrideJurisdiction, setOverrideJurisdiction] = useState("");
  const [hitlConfirmed, setHitlConfirmed] = useState(false);
  const [isSendingDecision, setIsSendingDecision] = useState(false);

  useEffect(() => {
    if (activeWorkspace) {
      setCompanyName(activeWorkspace.name);
    }
  }, [activeWorkspace]);

  const jobsQuery = useQuery({
    queryKey: ["workflow-jobs"],
    queryFn: listWorkflowJobs,
    refetchInterval: activeJob && activeJob.status === "running" ? 4000 : false,
  });

  const refreshSessionState = useCallback(async (sessionId: string) => {
    try {
      const st = await fetchWorkflowSessionState(sessionId);
      setSessionState(st);
    } catch {
      // session state may still be initializing
    }
  }, []);

  useEffect(() => {
    if (activeJob?.session_id) {
      refreshSessionState(activeJob.session_id);
    }
  }, [activeJob?.session_id, sse.events.length, refreshSessionState]);

  const treeStates = useMemo(
    () => deriveNodeStates(activeJob, sessionState, sse.events),
    [activeJob, sessionState, sse.events]
  );

  async function handleStartWorkflow(e: React.FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    setActionMsg(null);
    setDemoResult(null);
    setIsSubmitting(true);
    try {
      const job = await createSetupWorkflowJob({
        workflow_type: "dubai_company_setup",
        input_payload: {
          workspace_id: activeWorkspace?.id,
          company_name: companyName || "Dubai Venture FZ-LLC",
          industry_sector: industrySector,
          business_description: prompt,
          prompt,
          revenue_model: revenueModel,
          uae_local_market_required: uaeLocalMarket === "yes",
          preferred_setup_budget_aed: Number(budgetAed) || 35000,
        },
      });
      setActiveJob(job);
      setActionMsg(`Dispatched multi-agent job (${job.job_id.slice(0, 8)}...)`);
      jobsQuery.refetch();
      await sse.startStream(job.job_id);
      await refreshSessionState(job.session_id);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to launch AI workflow");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleRunDemo() {
    setErrorMsg(null);
    setActionMsg(null);
    setIsSubmitting(true);
    try {
      const res = await runTechStartupDemoWorkflow();
      setDemoResult(res);
      setActionMsg("Sample B2B SaaS Tech Startup Demonstration completed.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to run sample demo");
    } finally {
      setIsSubmitting(false);
    }
  }

  async function handleHitlDecision(decision: "approve" | "reject" | "request_changes") {
    if (!activeJob?.session_id) return;
    const pendingGate = sessionState?.pending_gate;
    if (!pendingGate?.gate_id) {
      setErrorMsg("Refresh the session to load its current approval gate.");
      return;
    }
    if (decision === "approve" && !hitlConfirmed) {
      setErrorMsg("Please tick the explicit confirmation checkbox before approving.");
      return;
    }
    setErrorMsg(null);
    setIsSendingDecision(true);
    const trimmedAuthority = overrideJurisdiction.trim();
    const mappedPathway = trimmedAuthority
      ? trimmedAuthority.toUpperCase().includes("DET") ||
        trimmedAuthority.toUpperCase().includes("MAINLAND")
        ? ("Mainland_DET" as const)
        : ("FreeZone" as const)
      : undefined;
    try {
      await submitWorkflowHitlDecision(activeJob.session_id, {
        gate_id: pendingGate.gate_id,
        gate_type: pendingGate.gate_type,
        decision: decision === "request_changes" ? "request_edits" : decision,
        authorized_by_user: decision === "approve",
        selected_pathway: mappedPathway,
        selected_authority: trimmedAuthority || undefined,
        decision_notes: reviewerNotes || `Submitted via AI Agent Workspace (${decision})`,
      });
      setActionMsg(`HITL decision '${decision}' submitted cleanly.`);
      setHitlConfirmed(false);
      await refreshSessionState(activeJob.session_id);
      jobsQuery.refetch();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to submit HITL decision");
    } finally {
      setIsSendingDecision(false);
    }
  }

  async function handleCancelSession() {
    if (!activeJob?.session_id) return;
    setErrorMsg(null);
    try {
      await cancelWorkflowSession(activeJob.session_id);
      setActionMsg("Workflow session cancelled cleanly.");
      await refreshSessionState(activeJob.session_id);
      jobsQuery.refetch();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to cancel session");
    }
  }

  const latestSseEvent = sse.events[sse.events.length - 1];
  const currentPhase = sessionState?.phase;
  const needsHitl =
    currentPhase === "HITL_GATE_1" ||
    currentPhase === "HITL_GATE_2" ||
    (currentPhase !== "COMPLETED" &&
      currentPhase !== "CANCELLED" &&
      currentPhase !== "FAILED" &&
      (Boolean(sessionState?.waiting_for_approval) ||
        latestSseEvent?.status === "awaiting_hitl" ||
        activeJob?.status === "awaiting_hitl"));

  const artifacts = useMemo(() => {
    if (sessionState?.artifacts?.length) return sessionState.artifacts;
    const vfs = sessionState?.vfs_files ?? {};
    return Object.entries(vfs).map(([path, content]) => ({
      path,
      title: path.split("/").pop() || path,
      summary: `${content.length.toLocaleString()} characters persisted in tenant-scoped VFS`,
      content,
    }));
  }, [sessionState]);

  const citations = useMemo(() => {
    if (sessionState?.citations?.length) return sessionState.citations;
    return sessionState?.regulatory_research?.citations ?? [];
  }, [sessionState]);

  return (
    <DashboardShell
      title="AI Agent Workspace"
      description="Live multi-agent execution, SSE telemetry, verified regulatory citations, workspace artifacts, and explicit Human-in-the-Loop approvals."
      actions={
        <Button
          type="button"
          variant="outline"
          size="sm"
          onClick={handleRunDemo}
          disabled={isSubmitting}
          className="gap-1.5"
        >
          <Sparkles className="h-4 w-4 text-primary" />
          Run Sample Startup Demo
        </Button>
      }
    >
      <div className="space-y-6">
        <WorkspaceSelectorBanner
          workspaces={workspaces}
          activeWorkspace={activeWorkspace}
          onSelect={selectWorkspace}
          isLoading={wsLoading}
          error={wsError}
        />

        {errorMsg || sse.error ? (
          <Alert variant="destructive">{errorMsg || sse.error}</Alert>
        ) : null}
        {actionMsg ? <Alert variant="success">{actionMsg}</Alert> : null}

        <div className="grid gap-6 xl:grid-cols-[400px_1fr]">
          {/* Left Column: Structured Launch Input + Recent Runs */}
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Bot className="h-4 w-4 text-primary" />
                  Launch Orchestrator Task
                </CardTitle>
                <CardDescription>
                  Protected by input guardrails. All external submissions pause for your approval.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleStartWorkflow} className="space-y-4">
                  <div className="space-y-1.5">
                    <Label htmlFor="agent-company">Proposed Company Name</Label>
                    <Input
                      id="agent-company"
                      value={companyName}
                      onChange={(e) => setCompanyName(e.target.value)}
                      placeholder="Crescent Cloud FZ-LLC"
                    />
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="space-y-1.5">
                      <Label htmlFor="agent-sector">Sector</Label>
                      <Input
                        id="agent-sector"
                        value={industrySector}
                        onChange={(e) => setIndustrySector(e.target.value)}
                      />
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="agent-budget">Setup Budget (AED)</Label>
                      <Input
                        id="agent-budget"
                        type="number"
                        value={budgetAed}
                        onChange={(e) => setBudgetAed(e.target.value)}
                      />
                    </div>
                  </div>
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="space-y-1.5">
                      <Label htmlFor="agent-rev-model">Revenue Model</Label>
                      <Select
                        id="agent-rev-model"
                        value={revenueModel}
                        onChange={(e) => setRevenueModel(e.target.value)}
                      >
                        <option value="B2B">B2B</option>
                        <option value="B2C">B2C</option>
                        <option value="B2G">B2G</option>
                        <option value="hybrid">Hybrid</option>
                      </Select>
                    </div>
                    <div className="space-y-1.5">
                      <Label htmlFor="agent-local-trade">Direct UAE Mainland Trade</Label>
                      <Select
                        id="agent-local-trade"
                        value={uaeLocalMarket}
                        onChange={(e) => setUaeLocalMarket(e.target.value)}
                      >
                        <option value="no">No (International / Digital)</option>
                        <option value="yes">Yes (Onshore Mainland Clients)</option>
                      </Select>
                    </div>
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="agent-prompt">Setup Objective / Advisory Brief</Label>
                    <Textarea
                      id="agent-prompt"
                      rows={4}
                      value={prompt}
                      onChange={(e) => setPrompt(e.target.value)}
                    />
                  </div>
                  <div className="flex gap-2">
                    <Button
                      type="submit"
                      disabled={isSubmitting || sse.isStreaming}
                      className="flex-1 gap-1.5"
                    >
                      <Play className="h-4 w-4" />
                      {sse.isStreaming ? "Streaming Live..." : "Run Multi-Agent Setup"}
                    </Button>
                    {activeJob ? (
                      <Button
                        type="button"
                        variant="outline"
                        onClick={handleCancelSession}
                        title="Cancel Session"
                      >
                        <StopCircle className="h-4 w-4 text-red-400" />
                      </Button>
                    ) : null}
                  </div>
                </form>
              </CardContent>
            </Card>

            <Card>
              <CardHeader className="pb-3">
                <CardTitle className="text-sm">Recent Tenant Sessions</CardTitle>
              </CardHeader>
              <CardContent className="space-y-2 text-xs">
                {(jobsQuery.data ?? []).length === 0 ? (
                  <p className="text-muted-foreground">No workflow jobs recorded yet.</p>
                ) : (
                  (jobsQuery.data ?? []).slice(0, 5).map((job) => (
                    <button
                      key={job.job_id}
                      type="button"
                      onClick={() => {
                        setActiveJob(job);
                        refreshSessionState(job.session_id);
                      }}
                      className={`flex w-full items-center justify-between rounded-md border p-2.5 text-left transition ${
                        activeJob?.job_id === job.job_id
                          ? "border-primary bg-primary/10"
                          : "border-border hover:bg-muted/50"
                      }`}
                    >
                      <div className="truncate pr-2">
                        <div className="font-semibold">{job.workflow_type}</div>
                        <div className="truncate text-[11px] text-muted-foreground">
                          {new Date(job.created_at).toLocaleString()}
                        </div>
                      </div>
                      <Badge variant="outline">{job.status}</Badge>
                    </button>
                  ))
                )}
              </CardContent>
            </Card>
          </div>

          {/* Right Column: Hierarchical Execution Tree + SSE Progress + HITL + Sources + Artifacts */}
          <div className="space-y-6">
            <Card>
              <CardHeader>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <CardTitle className="text-base">Agent Execution Hierarchy</CardTitle>
                    <CardDescription>
                      Visible coordination trace across Root Orchestrator and 5 domain specialists.
                    </CardDescription>
                  </div>
                  {stateBadge(treeStates.orchestrator)}
                </div>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="rounded-lg border border-primary/30 bg-primary/5 p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-sm">dubai-biznavigator-orchestrator</span>
                    {stateBadge(treeStates.orchestrator)}
                  </div>
                  <p className="mt-1 text-xs text-muted-foreground">
                    Coordinates intake verification, research delegation, artifact synthesis, and
                    mandatory HITL checkpoints.
                  </p>
                </div>

                <div className="grid gap-3 border-l-2 border-border pl-4 sm:grid-cols-2">
                  {SPECIALISTS.map((spec) => (
                    <div
                      key={spec.key}
                      className="rounded-lg border border-border bg-card p-3 space-y-1.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="text-xs font-semibold">{spec.label}</span>
                        {stateBadge(treeStates.children[spec.key] ?? "Pending")}
                      </div>
                      <p className="text-[11px] text-muted-foreground">{spec.role}</p>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {needsHitl ? (
              <Card className="border-amber-500/50 bg-amber-500/5">
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="flex items-center gap-2 text-base text-amber-200">
                      <ShieldAlert className="h-5 w-5 text-amber-400" />
                      Human-in-the-Loop Approval Required
                    </CardTitle>
                    <Badge variant="outline">
                      {sessionState?.phase ?? sessionState?.hitl_gate ?? "HITL Checkpoint"}
                    </Badge>
                  </div>
                  <CardDescription className="text-amber-100/80">
                    Review the proposed payload, governing consequences, and verification evidence
                    before authorizing progression. Automated payments stay permanently locked.
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="max-h-56 overflow-auto rounded-md border border-border bg-background/80 p-3 font-mono text-xs">
                    <pre>
                      {JSON.stringify(
                        sessionState?.hitl_preview ??
                          (sessionState?.phase === "HITL_GATE_2"
                            ? {
                                phase: sessionState.phase,
                                registration_payload: sessionState.registration_payload,
                                audit_report: sessionState.audit_report,
                              }
                            : sessionState?.licensing_recommendation) ?? {
                            session_id: activeJob?.session_id,
                            status: activeJob?.status,
                            note: "Awaiting explicit founder sign-off on recommended jurisdiction or prepared registration payload.",
                          },
                        null,
                        2
                      )}
                    </pre>
                  </div>

                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="space-y-1">
                      <Label htmlFor="hitl-jurisdiction">Optional Jurisdiction Override</Label>
                      <Input
                        id="hitl-jurisdiction"
                        placeholder="e.g. Dubai Internet City (DIC) or DET Mainland"
                        value={overrideJurisdiction}
                        onChange={(e) => setOverrideJurisdiction(e.target.value)}
                      />
                    </div>
                    <div className="space-y-1">
                      <Label htmlFor="hitl-notes">Reviewer Notes / Change Request</Label>
                      <Input
                        id="hitl-notes"
                        placeholder="Approved after confirming capital & office model"
                        value={reviewerNotes}
                        onChange={(e) => setReviewerNotes(e.target.value)}
                      />
                    </div>
                  </div>

                  <label className="flex items-start gap-2 rounded-md border border-border bg-background/50 p-3 text-xs">
                    <input
                      type="checkbox"
                      checked={hitlConfirmed}
                      onChange={(e) => setHitlConfirmed(e.target.checked)}
                    />
                    <span>
                      I confirm I have reviewed the structured summary, official source citations,
                      and trade-offs. I understand that approving this gate advances preparation
                      only and never initiates automated fee payments.
                    </span>
                  </label>

                  <div className="flex flex-wrap gap-3">
                    <Button
                      type="button"
                      onClick={() => handleHitlDecision("approve")}
                      disabled={isSendingDecision}
                    >
                      Approve Checkpoint
                    </Button>
                    <Button
                      type="button"
                      variant="outline"
                      onClick={() => handleHitlDecision("request_changes")}
                      disabled={isSendingDecision}
                    >
                      Request Changes
                    </Button>
                    <Button
                      type="button"
                      variant="ghost"
                      onClick={() => handleHitlDecision("reject")}
                      disabled={isSendingDecision}
                      className="text-red-300 hover:text-red-200"
                    >
                      Reject
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ) : null}

            {/* Real-time SSE Milestone Feed (sanitized; never chain-of-thought) */}
            <Card>
              <CardHeader className="pb-3">
                <div className="flex items-center justify-between">
                  <CardTitle className="text-base">Sanitized Real-Time Progress Stream</CardTitle>
                  <Badge variant="outline">
                    {sse.isStreaming ? "Connected (SSE)" : `${sse.events.length} Events`}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="max-h-64 space-y-2 overflow-y-auto text-xs">
                {sse.events.length === 0 ? (
                  <div className="flex items-center gap-2 text-muted-foreground">
                    <AlertCircle className="h-4 w-4" />
                    <span>
                      Launch a multi-agent workflow or run the Sample Startup Demo to stream live
                      stage updates.
                    </span>
                  </div>
                ) : (
                  sse.events.map((evt) => (
                    <div
                      key={evt.event_id}
                      className="flex items-start justify-between gap-3 rounded-md border border-border bg-muted/20 px-3 py-2"
                    >
                      <div>
                        <span className="font-semibold text-primary">[{evt.event_type}]</span>{" "}
                        <span>{evt.message}</span>
                      </div>
                      <span className="shrink-0 text-[11px] text-muted-foreground">
                        {new Date(evt.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                  ))
                )}
              </CardContent>
            </Card>

            {/* Sample Demo Result Banner if triggered */}
            {demoResult ? (
              <Card className="border-primary/40">
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base">Sample B2B SaaS Tech Startup Demo</CardTitle>
                    <Badge>Sample Demonstration Output</Badge>
                  </div>
                  <CardDescription>
                    Clearly labeled synthetic walkthrough of the 5-agent Dubai setup pipeline.
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <pre className="max-h-72 overflow-auto rounded-md border border-border bg-muted/30 p-3 font-mono text-xs">
                    {JSON.stringify(demoResult, null, 2)}
                  </pre>
                </CardContent>
              </Card>
            ) : null}

            {/* Research Source Cards & Artifacts */}
            <div className="grid gap-6 md:grid-cols-2">
              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm">Verified Source Citations</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-xs">
                  {citations.length === 0 ? (
                    <p className="text-muted-foreground">
                      Official UAE portal citations attached during Regulatory Researcher stage
                      appear here.
                    </p>
                  ) : (
                    citations.map((cit, i) => {
                      const portalUrl = cit.source_url || cit.url;
                      return (
                        <div key={i} className="rounded-md border border-border p-2.5 space-y-1">
                          <div className="flex items-center justify-between font-semibold">
                            <span>{cit.authority || cit.source_name || cit.title}</span>
                            {portalUrl ? (
                              <a
                                href={portalUrl}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 text-primary hover:underline"
                              >
                                Portal <ExternalLink className="h-3 w-3" />
                              </a>
                            ) : null}
                          </div>
                          <p className="text-muted-foreground">
                            {cit.excerpt || cit.summary || cit.title}
                          </p>
                        </div>
                      );
                    })
                  )}
                </CardContent>
              </Card>

              <Card>
                <CardHeader className="pb-3">
                  <CardTitle className="text-sm">Generated Workspace Artifacts</CardTitle>
                </CardHeader>
                <CardContent className="space-y-2 text-xs">
                  {artifacts.length === 0 ? (
                    <p className="text-muted-foreground">
                      Session artifacts (`/workspace/*`) generated by specialist agents appear here.
                    </p>
                  ) : (
                    artifacts.map((art, i) => (
                      <div key={i} className="rounded-md border border-border p-2.5 space-y-1">
                        <div className="flex items-center gap-1.5 font-semibold">
                          <FileText className="h-3.5 w-3.5 text-primary" />
                          <span>{art.title || art.path}</span>
                        </div>
                        <div className="text-[11px] text-muted-foreground">{art.path}</div>
                        {art.summary ? (
                          <p className="text-muted-foreground">{art.summary}</p>
                        ) : null}
                      </div>
                    ))
                  )}
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </div>
    </DashboardShell>
  );
}
