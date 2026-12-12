import { authenticatedFetch, getStoredTokens } from "@/services/authClient";
import { frontendEnv } from "@/lib/env";
import type { WorkflowJobResponse } from "@/types/workflow";
import type {
  BankingPackageResponse,
  BankingPartnerSummary,
  BusinessIntakeProfile,
  CalendarNotificationDispatchResponse,
  DocumentUploadResponse,
  ExecuteRegistrationResponse,
  FinancialAssumptions,
  HITLRegistrationPreviewResponse,
  KnowledgeBaseChunkHit,
  ObservabilityMetricsResponse,
  PersistedComplianceAssessmentSummary,
  PersistedFinancialProjectionResponse,
  PersistedLicensingRecommendationResponse,
  RegulatoryAlertResponse,
  SavedIntakeResponse,
  ScoringWeights,
  StructuredRegulatoryFindings,
  SubmitBankingPackageResponse,
  TrustedSourceResponse,
  WorkflowSessionState,
  WorkspaceCalendarItemResponse,
  WorkspaceComplianceAssessmentResponse,
} from "@/types/platform";

async function parseApiError(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as { detail?: unknown; message?: string };
    if (typeof data.detail === "string") {
      return data.detail;
    }
    if (Array.isArray(data.detail)) {
      return data.detail
        .map((item) =>
          typeof item === "object" && item && "msg" in item
            ? String((item as { msg: unknown }).msg)
            : JSON.stringify(item)
        )
        .join("; ");
    }
    if (data.message) {
      return data.message;
    }
  } catch {
    // fallback to HTTP status
  }
  return `Request failed with HTTP ${response.status}`;
}

async function apiJson<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await authenticatedFetch(path, init);
  if (!response.ok) {
    throw new Error(await parseApiError(response));
  }
  return (await response.json()) as T;
}

export async function triggerDownloadBlob(path: string, fallbackFileName: string): Promise<void> {
  const response = await authenticatedFetch(path, { method: "GET" });
  if (!response.ok) {
    throw new Error(await parseApiError(response));
  }
  const blob = await response.blob();
  const disposition = response.headers.get("content-disposition") ?? "";
  const match = /filename="?([^"]+)"?/i.exec(disposition);
  const fileName = match?.[1] ?? fallbackFileName;

  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = fileName;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

// --- Workflows & Multi-Agent Execution ---

export async function listWorkflowJobs(): Promise<WorkflowJobResponse[]> {
  return apiJson<WorkflowJobResponse[]>("/api/v1/workflows/jobs", { method: "GET" });
}

export async function createSetupWorkflowJob(input: {
  session_id?: string;
  workflow_type?: string;
  input_payload: Record<string, unknown>;
}): Promise<WorkflowJobResponse> {
  return apiJson<WorkflowJobResponse>("/api/v1/workflows/jobs", {
    method: "POST",
    body: JSON.stringify({
      session_id: input.session_id ?? `sess-${crypto.randomUUID()}`,
      workflow_type: input.workflow_type ?? "dubai_company_setup",
      input_payload: input.input_payload,
    }),
  });
}

export async function fetchWorkflowJobStatus(jobId: string): Promise<WorkflowJobResponse> {
  return apiJson<WorkflowJobResponse>(`/api/v1/workflows/jobs/${encodeURIComponent(jobId)}`, {
    method: "GET",
  });
}

export async function fetchWorkflowSessionState(sessionId: string): Promise<WorkflowSessionState> {
  return apiJson<WorkflowSessionState>(
    `/api/v1/workflows/sessions/${encodeURIComponent(sessionId)}/state`,
    { method: "GET" }
  );
}

export async function submitWorkflowHitlDecision(
  sessionId: string,
  payload: {
    gate_id: string;
    gate_type: "jurisdiction_lock" | "submission_signoff";
    decision: "approve" | "reject" | "request_edits";
    authorized_by_user: boolean;
    selected_pathway?: "Mainland_DET" | "FreeZone";
    selected_authority?: string;
    decision_notes?: string;
  }
): Promise<Record<string, unknown>> {
  return apiJson<Record<string, unknown>>(
    `/api/v1/workflows/sessions/${encodeURIComponent(sessionId)}/approve`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function cancelWorkflowSession(sessionId: string): Promise<Record<string, unknown>> {
  return apiJson<Record<string, unknown>>(
    `/api/v1/workflows/sessions/${encodeURIComponent(sessionId)}/cancel`,
    { method: "POST" }
  );
}

export async function runTechStartupDemoWorkflow(): Promise<Record<string, unknown>> {
  return apiJson<Record<string, unknown>>("/api/v1/workflows/demo", { method: "POST" });
}

// --- Observability KPIs ---

export async function fetchObservabilityMetrics(): Promise<ObservabilityMetricsResponse> {
  return apiJson<ObservabilityMetricsResponse>("/api/v1/observability/metrics", { method: "GET" });
}

// --- Phase 9: Business Intake & Licensing Strategist ---

export async function fetchBusinessIntake(workspaceId: string): Promise<SavedIntakeResponse> {
  return apiJson<SavedIntakeResponse>(
    `/api/v1/licensing/intake/${encodeURIComponent(workspaceId)}`,
    { method: "GET" }
  );
}

export async function saveBusinessIntake(
  workspaceId: string,
  profile: BusinessIntakeProfile
): Promise<SavedIntakeResponse> {
  return apiJson<SavedIntakeResponse>(
    `/api/v1/licensing/intake/${encodeURIComponent(workspaceId)}`,
    {
      method: "PUT",
      body: JSON.stringify(profile),
    }
  );
}

export async function analyzeWorkspaceLicensing(
  workspaceId: string,
  input: { intake_override?: BusinessIntakeProfile; weights?: ScoringWeights } = {}
): Promise<PersistedLicensingRecommendationResponse> {
  return apiJson<PersistedLicensingRecommendationResponse>(
    `/api/v1/licensing/workspaces/${encodeURIComponent(workspaceId)}/analyze`,
    {
      method: "POST",
      body: JSON.stringify(input),
    }
  );
}

export async function fetchLatestRecommendation(
  workspaceId: string
): Promise<PersistedLicensingRecommendationResponse> {
  return apiJson<PersistedLicensingRecommendationResponse>(
    `/api/v1/licensing/workspaces/${encodeURIComponent(workspaceId)}/recommendation`,
    { method: "GET" }
  );
}

export async function submitLicensingDecision(
  recommendationId: string,
  payload: {
    selected_jurisdiction: string;
    selected_licence_type: string;
    user_decision: "approved" | "selected_alternative" | "request_changes" | "rejected";
    decision_notes: string;
  }
): Promise<PersistedLicensingRecommendationResponse> {
  return apiJson<PersistedLicensingRecommendationResponse>(
    `/api/v1/licensing/recommendations/${encodeURIComponent(recommendationId)}/decision`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

// --- Phase 8: UAE Regulatory Research Engine & Alerts ---

export async function listOfficialRegulatorySources(): Promise<TrustedSourceResponse[]> {
  return apiJson<TrustedSourceResponse[]>("/api/v1/regulatory/sources", { method: "GET" });
}

export async function runRegulatoryResearch(payload: {
  question: string;
  sector: string;
  jurisdictions: string[];
  uae_local_trade: boolean;
}): Promise<StructuredRegulatoryFindings> {
  return apiJson<StructuredRegulatoryFindings>("/api/v1/regulatory/research", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function searchRegulatoryKnowledgeBase(payload: {
  query: string;
  jurisdiction?: string | null;
  include_historical?: boolean;
  limit?: number;
}): Promise<KnowledgeBaseChunkHit[]> {
  return apiJson<KnowledgeBaseChunkHit[]>("/api/v1/regulatory/kb/search", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function listRegulatoryAlerts(
  workspaceId?: string
): Promise<RegulatoryAlertResponse[]> {
  const qs = workspaceId ? `?workspace_id=${encodeURIComponent(workspaceId)}` : "";
  return apiJson<RegulatoryAlertResponse[]>(`/api/v1/regulatory/alerts${qs}`, {
    method: "GET",
  });
}

export async function reviewRegulatoryAlert(
  alertId: string,
  payload: { decision: "reviewed" | "applied_after_review" | "dismissed"; notes: string }
): Promise<RegulatoryAlertResponse> {
  return apiJson<RegulatoryAlertResponse>(
    `/api/v1/regulatory/alerts/${encodeURIComponent(alertId)}/review`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

// --- Phase 10: Registration Form Automation & Document Extraction ---

export async function uploadRegistrationDocument(
  workspaceId: string,
  file: File
): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const tokens = getStoredTokens();
  const headers = new Headers();
  if (tokens?.accessToken) {
    headers.set("Authorization", `Bearer ${tokens.accessToken}`);
  }
  const response = await fetch(
    `${frontendEnv.apiBaseUrl}/api/v1/registration/workspaces/${encodeURIComponent(workspaceId)}/documents`,
    {
      method: "POST",
      headers,
      body: formData,
      cache: "no-store",
    }
  );
  if (!response.ok) {
    throw new Error(await parseApiError(response));
  }
  return (await response.json()) as DocumentUploadResponse;
}

export async function verifyUploadedDocument(
  documentId: string,
  payload: { confirmed_fields: Record<string, unknown>; verified: boolean; notes: string }
): Promise<Record<string, unknown>> {
  return apiJson<Record<string, unknown>>(
    `/api/v1/registration/documents/${encodeURIComponent(documentId)}/verify`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function prepareRegistrationDossier(
  workspaceId: string,
  payload: {
    target_authority: string;
    pathway?: "Mainland_DET" | "FreeZone" | null;
    licence_track: string;
    proposed_company_name?: string | null;
    trade_name_candidates?: string[];
    ejari_or_facility_ref?: string | null;
    share_capital_aed?: number;
    supporting_document_ids?: string[];
  }
): Promise<HITLRegistrationPreviewResponse> {
  return apiJson<HITLRegistrationPreviewResponse>(
    `/api/v1/registration/workspaces/${encodeURIComponent(workspaceId)}/prepare`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function approveRegistrationPayload(
  payloadId: string,
  payload: { authorized_by_user: boolean; notes: string }
): Promise<HITLRegistrationPreviewResponse> {
  return apiJson<HITLRegistrationPreviewResponse>(
    `/api/v1/registration/payloads/${encodeURIComponent(payloadId)}/approve`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function executeRegistrationPayload(
  payloadId: string,
  payload: { attempt_automated_payment: boolean; confirmation_notes: string }
): Promise<ExecuteRegistrationResponse> {
  return apiJson<ExecuteRegistrationResponse>(
    `/api/v1/registration/payloads/${encodeURIComponent(payloadId)}/execute`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function downloadRegistrationForm(
  payloadId: string,
  fileFormat: "docx" | "pdf" | "markdown"
): Promise<void> {
  const ext = fileFormat === "markdown" ? "md" : fileFormat;
  await triggerDownloadBlob(
    `/api/v1/registration/payloads/${encodeURIComponent(payloadId)}/download/${fileFormat}`,
    `uae-registration-dossier.${ext}`
  );
}

// --- Phase 11: Corporate Banking Readiness & Financial Engine ---

export async function listBankingPartners(params?: {
  jurisdiction_pathway?: string;
  licence_category?: string;
  is_uae_resident_founder?: boolean;
}): Promise<BankingPartnerSummary[]> {
  const qs = new URLSearchParams();
  if (params?.jurisdiction_pathway) qs.set("jurisdiction_pathway", params.jurisdiction_pathway);
  if (params?.licence_category) qs.set("licence_category", params.licence_category);
  if (params?.is_uae_resident_founder !== undefined) {
    qs.set("is_uae_resident_founder", String(params.is_uae_resident_founder));
  }
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return apiJson<BankingPartnerSummary[]>(`/api/v1/banking/partners${suffix}`, { method: "GET" });
}

export async function createFinancialProjections(
  workspaceId: string,
  payload: { assumptions: Partial<FinancialAssumptions>; title?: string }
): Promise<PersistedFinancialProjectionResponse> {
  return apiJson<PersistedFinancialProjectionResponse>(
    `/api/v1/banking/workspaces/${encodeURIComponent(workspaceId)}/projections`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function updateProjectionAssumptions(
  projectionId: string,
  overrides: Record<string, number>
): Promise<PersistedFinancialProjectionResponse> {
  return apiJson<PersistedFinancialProjectionResponse>(
    `/api/v1/banking/projections/${encodeURIComponent(projectionId)}/assumptions`,
    {
      method: "PATCH",
      body: JSON.stringify({ overrides }),
    }
  );
}

export async function assessBankingReadiness(
  workspaceId: string,
  payload: {
    readiness_profile: Record<string, unknown>;
    assumptions?: Partial<FinancialAssumptions>;
    source_of_funds_notes?: string;
  }
): Promise<BankingPackageResponse> {
  return apiJson<BankingPackageResponse>(
    `/api/v1/banking/workspaces/${encodeURIComponent(workspaceId)}/readiness`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function downloadBankingBusinessPlanPdf(workspaceId: string): Promise<void> {
  await triggerDownloadBlob(
    `/api/v1/banking/workspaces/${encodeURIComponent(workspaceId)}/business-plan/pdf`,
    "uae-bank-ready-business-plan.pdf"
  );
}

export async function approveBankingPackage(
  packageId: string,
  payload: { authorized_by_user: boolean; approved_partner_integration: boolean; notes: string }
): Promise<BankingPackageResponse> {
  return apiJson<BankingPackageResponse>(
    `/api/v1/banking/packages/${encodeURIComponent(packageId)}/approve`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function submitBankingPackage(
  packageId: string,
  payload: { initiate_transaction: boolean; notes: string }
): Promise<SubmitBankingPackageResponse> {
  return apiJson<SubmitBankingPackageResponse>(
    `/api/v1/banking/packages/${encodeURIComponent(packageId)}/submit`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

// --- Phase 12: UAE Tax & Regulatory Compliance Engine ---

export async function runComplianceAssessment(
  workspaceId: string,
  payload: {
    profile: Record<string, unknown>;
    regenerate_calendar?: boolean;
  }
): Promise<WorkspaceComplianceAssessmentResponse> {
  return apiJson<WorkspaceComplianceAssessmentResponse>(
    `/api/v1/compliance/workspaces/${encodeURIComponent(workspaceId)}/assess`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );
}

export async function listComplianceAssessments(
  workspaceId: string
): Promise<PersistedComplianceAssessmentSummary[]> {
  return apiJson<PersistedComplianceAssessmentSummary[]>(
    `/api/v1/compliance/workspaces/${encodeURIComponent(workspaceId)}/assessments`,
    { method: "GET" }
  );
}

export async function fetchComplianceCalendar(
  workspaceId: string
): Promise<WorkspaceCalendarItemResponse[]> {
  return apiJson<WorkspaceCalendarItemResponse[]>(
    `/api/v1/compliance/workspaces/${encodeURIComponent(workspaceId)}/calendar`,
    { method: "GET" }
  );
}

export async function dispatchComplianceNotifications(
  workspaceId: string
): Promise<CalendarNotificationDispatchResponse> {
  return apiJson<CalendarNotificationDispatchResponse>(
    `/api/v1/compliance/workspaces/${encodeURIComponent(workspaceId)}/calendar/notify`,
    {
      method: "POST",
      body: JSON.stringify({}),
    }
  );
}

export async function evaluateComplianceRegulatoryChange(payload: {
  authority: string;
  title: string;
  change_summary: string;
  source_url: string;
  effective_date?: string | null;
}): Promise<Record<string, unknown>> {
  return apiJson<Record<string, unknown>>("/api/v1/compliance/changes/evaluate", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
