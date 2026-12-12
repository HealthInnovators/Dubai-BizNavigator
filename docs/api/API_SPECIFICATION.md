# Dubai BizNavigator — API Specification & Endpoint Inventory

- **Version:** 2.0
- **Date:** 2026-12-08
- **Protocol:** HTTPS (TLS 1.3), JSON (`application/json`), Server-Sent Events (`text/event-stream`)
- **Validation:** Pydantic v2 Request/Response Contracts

---

## 1. Complete API Endpoint Inventory

| Endpoint ID | Method & Path | Auth | Rate Limit | Purpose | Current Status |
|---|---|---|---|---|---|
| **SYS-01** | `GET /api/v1/health` | Public | None | Liveness status | **Implemented** |
| **SYS-02** | `GET /api/v1/ready` | Public | None | Readiness probe (DB + Checkpointer) | **Implemented** |
| **AUTH-01** | `POST /api/v1/auth/register`, `POST /verify-email`, `POST /resend-verification` | Public | 10/min | Register user/org & single-use email verification | **Implemented** |
| **AUTH-02** | `POST /api/v1/auth/login`, `POST /refresh`, `POST /logout`, `POST /switch-organization` | Public / JWT | 20/min | JWT Bearer + rotatable refresh tokens + reuse purge | **Implemented** |
| **AUTH-03** | `POST /api/v1/auth/password-reset/request`, `POST /confirm` | Public | 10/min | Expiring single-use reset + all-session revocation | **Implemented** |
| **AUTH-04** | `GET /PATCH /api/v1/auth/me`, `GET /DELETE /sessions/{id}`, `POST /sessions/revoke-all` | JWT | 60/min | Profile management, RBAC permissions, session control | **Implemented** |
| **AUTH-05** | `GET /api/v1/auth/oidc/providers`, `POST /oidc/{provider}/callback` | Public | 20/min | Extensible RS256/JWKS OAuth2/OIDC SSO adapter | **Implemented** |
| **ORG-01** | `POST /api/v1/organizations`, `GET/PATCH /organizations/current`, `GET /audit-logs` | JWT + RBAC | 60/min | Multi-org creation, settings, redacted audit logs | **Implemented** |
| **ORG-02** | `GET/PATCH/DELETE /api/v1/organizations/members*`, `/invitations*` | JWT + RBAC | 30/min | 7-role RBAC assignment, anti-escalation, team invites | **Implemented** |
| **WS-01** | `POST/GET /api/v1/workspaces`, `GET/PATCH /workspaces/{id}`, `/*/shares*`, `/*/artifacts` | JWT + RBAC | 60/min | Workspace CRUD & selective workspace/artifact sharing | **Implemented** |
| **INT-01** | `POST /api/v1/workflows/jobs` | JWT + RBAC | 30/min | Enqueue `dubai_company_setup` or diagnostic job | **Implemented** |
| **INT-01b** | `GET /api/v1/workflows/jobs/{job_id}`, `GET /sessions/{session_id}/state` | JWT + RBAC | 60/min | Inspect job status, LangGraph state & `/workspace/*` VFS artifacts | **Implemented** |
| **INT-02** | `GET /api/v1/workflows/jobs/{job_id}/events`, `POST /stream` | JWT + RBAC | 20/min | Stream sanitized DeepAgents & LangGraph execution over SSE | **Implemented** |
| **INT-03** | `POST /api/v1/workflows/sessions/{session_id}/approve`, `/cancel`, `/demo` | JWT + RBAC | 10/min | Resolve **Gate 1** / **Gate 2**, cancel workflows, or run sample demo | **Implemented** |
| **MEM-01** | `GET/POST /api/v1/memory/records`, `PATCH/DELETE /records/{id}`, `DELETE /user` | JWT + RBAC | 60/min | Mem0 search, PII-screened add/update/delete, and right-to-erasure | **Implemented** |
| **MEM-02** | `GET /api/v1/memory/context`, `GET/PUT /consent`, `GET/PATCH /policy`, `GET /audit-logs` | JWT + RBAC | 60/min | Cross-session context recovery, user consent, org policy, audit logs | **Implemented** |
| **SEC-01** | `GET /api/v1/guardrails/policies`, `POST /evaluate-input`, `POST /evaluate-output` | JWT + RBAC | 60/min | Inspect NeMo Guardrails policies & validate prompt/output safety | **Implemented** |
| **OBS-01** | `GET /api/v1/observability/metrics` | JWT + RBAC | 60/min | Aggregated AI KPIs, Langfuse health, OTLP isolation & PRD benchmarks | **Implemented** |
| **INT-04** | `GET /v1/workspaces/{workspace_id}/artifacts` | JWT | 60/min | Fetch structured entities, Markdown reports & S3 presigned download URLs | Partial (needs S3 + DB) |
| **INT-04b** | `GET /v1/workspaces/{workspace_id}/artifacts/{filename}` | JWT | 60/min | Stream/download individual artifact (MD/JSON/PDF) | Planned (Phase 4) |
| **MON-01** | `GET /v1/workspaces/{workspace_id}/alerts` | JWT | 60/min | Fetch workspace-impacting `RegulatoryAlert` feed | Partial (needs DB RLS persistence) |
| **MON-02** | `POST /v1/workspaces/{workspace_id}/alerts/{alert_id}/ack` | JWT | 30/min | Acknowledge regulatory alert | Planned (Phase 4) |
| **INT-05** | `POST /v1/webhooks/banking` | HMAC-SHA256 | 120/min | Receive asynchronous bank KYC/KYB partner status callbacks with Redis replay guard | Partial (needs Redis replay check + DB state update) |
| **AUD-01** | `GET /v1/workspaces/{workspace_id}/audit-logs` | JWT | 30/min | Retrieve immutable compliance & HITL audit trail with `langfuse_trace_id` links | Planned (Phase 2) |

---

## 2. Canonical Contracts & Dual-Gate HITL Schema

### 2.1 `POST /v1/sessions/{session_id}/approve`
Supports both BRD/SRD human approval gates explicitly:

```json
{
  "gate_id": "gate_01_a9f3",
  "gate_type": "jurisdiction_lock",
  "decision": "approve",
  "authorized_by_user": true,
  "selected_pathway": "FreeZone",
  "selected_authority": "DMCC",
  "payload_updates": null,
  "decision_notes": "Confirmed DMCC for commodities consultancy."
}
```

- When `gate_type == "jurisdiction_lock"`, `selected_pathway` and `selected_authority` are required upon `decision == "approve"`.
- When `gate_type == "submission_signoff"`, `authorized_by_user == true` is required before `RegistrationPayload.hitl_approved` and `BankingReadinessPackage.hitl_approved` flip to `true`.
- If `decision == "request_edits"`, `decision_notes` is forwarded into the resumed LangGraph state so the targeted subagent revises the draft without external submission.

### 2.2 SSE Event Framing (`POST /v1/sessions/{session_id}/messages`)
Per **ADR-001**, browser clients consume this endpoint with `fetch()` + `ReadableStream` rather than `EventSource`.

| SSE `event` | Data Payload Schema | Client Handling |
|---|---|---|
| `agent_progress` | `{"agent_name": str, "status": str, "message": str, "artifact_updated": str \| null, "trace_id": str}` | Updates live specialist timeline & reasoning feed |
| `ui_surface` | Discriminated typed UI payload (`intake_form`, `licensing_matrix`, `hitl_gate_1`, `hitl_gate_2`, `business_plan`, `regulatory_alert`) | Validated by Zod and rendered via shadcn/ui React components |
| `hitl_interrupt` | `{"gate_id": str, "gate_type": "jurisdiction_lock" \| "submission_signoff", "summary": str, "payload_snapshot": dict}` | Opens explicit human approval dialog and blocks progression |
| `agent_error` | `{"code": str, "message": str, "recoverable": bool, "trace_id": str}` | Displays honest error state + retry trigger |
| `stream_complete` | `{"status": "completed", "trace_id": str, "disclaimer": str}` | Closes stream & persists completed state |

---

## 3. Standard Error Envelope

All non-2xx JSON responses follow RFC 7807-inspired structured error format:

```json
{
  "error": {
    "code": "HITL_APPROVAL_REQUIRED",
    "message": "Explicit Gate 2 human authorization is required before banking transmission.",
    "trace_id": "lf_trace_82c10a...",
    "details": {}
  }
}
```

---

## 4. UAE Regulatory Research Engine Endpoints (Phase 8)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/regulatory/sources` | `workspace:read` | List configured official UAE regulatory sources filtered by jurisdiction, category, or sector |
| `POST` | `/api/v1/regulatory/sources` | `compliance:review` | Register or update a trusted official UAE regulatory source and sync to `regulatory_sources` |
| `POST` | `/api/v1/regulatory/research` | `workflow:execute` | Run 10-step research workflow, attach verified citations, exclude unverified claims, and invoke `compliance-auditor` |
| `POST` | `/api/v1/regulatory/kb/search` | `workspace:read` | Semantic search over `RegulatoryDocumentChunk` (`pgvector` / similarity fallback) with optional historical version flag |
| `GET` | `/api/v1/regulatory/kb/documents/{document_id}/versions` | `workspace:read` | List all preserved historical versions for a canonical regulatory document |
| `POST` | `/api/v1/regulatory/monitor/run` | `compliance:review` | Run on-demand regulatory monitoring and emit tenant-scoped review-gated alerts |
| `GET` | `/api/v1/regulatory/alerts` | `workspace:read` | List tenant-scoped workspace regulatory change alerts under PostgreSQL RLS |
| `POST` | `/api/v1/regulatory/alerts/{alert_id}/review` | `compliance:review` | Mark a significant regulatory alert reviewed without auto-modifying approved `RegistrationPayload` records |

---

## 5. Business Model Analyzer & Licensing Strategist Endpoints (Phase 9)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| `PUT` | `/api/v1/licensing/intake/{workspace_id}` | `workspace:write` | Save complete or incomplete 18-field Phase 9 business intake draft with completeness calculation |
| `GET` | `/api/v1/licensing/intake/{workspace_id}` | `workspace:read` | Resume previously saved business intake profile |
| `POST` | `/api/v1/licensing/workspaces/{workspace_id}/analyze` | `workflow:execute` | Run weighted 11-criterion evaluation across Mainland DET (Normal/Instant) & Free Zones and persist versioned matrix |
| `GET` | `/api/v1/licensing/workspaces/{workspace_id}/recommendation` | `workspace:read` | Fetch latest recommendation matrix, cost source attribution, trade-off explanation & approval status |
| `POST` | `/api/v1/licensing/recommendations/{recommendation_id}/decision` | `hitl:approve` | Record explicit founder jurisdiction/licence decision (`selected_jurisdiction`, `selected_licence_type`, `user_decision`, `decision_timestamp`, `recommendation_version`) |
| `POST` | `/api/v1/licensing/workspaces/{workspace_id}/proceed-check` | `workflow:execute` | Enforce Gate 1 check blocking downstream registration preparation until explicit founder approval exists |

---

## 6. Registration Form Automation & Document Extraction Endpoints (Phase 10)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/registration/workspaces/{workspace_id}/documents` | `workspace:write` | Upload PDF/DOCX/Image identity/formation docs to AES-256 S3, classify, score confidence, and mask KYC fields without inference |
| `POST` | `/api/v1/registration/documents/{document_id}/verify` | `workspace:write` | Record human verification and confirmed metadata for an uploaded document |
| `POST` | `/api/v1/registration/workspaces/{workspace_id}/prepare` | `workflow:execute` | Validate via authority adapter (`DET`/`DMCC`/`DIFC`/`DIC`), build forms/checklists, and return HITL review preview |
| `GET` | `/api/v1/registration/payloads/{payload_id}` | `workspace:read` | Inspect full payload, missing fields, supporting docs, and target authority capabilities |
| `POST` | `/api/v1/registration/payloads/{payload_id}/approve` | `hitl:approve` | Record explicit HITL approval event & immutable `AuditLog` prior to export/submission |
| `POST` | `/api/v1/registration/payloads/{payload_id}/execute` | `hitl:approve` | Re-validate HITL authorization at execution time; export bundle while enforcing `payment_execution_blocked=True` |
| `GET` | `/api/v1/registration/payloads/{payload_id}/download/{file_format}` | `workspace:read` | Download rendered `docx`, `pdf`, or `markdown` registration forms & checklist |

---

## 7. Corporate Banking Readiness & Financial Engine Endpoints (Phase 11)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/banking/partners` | `workspace:read` | List sandbox banking adapters & 13-category KYB/KYC requirement checklists |
| `POST` | `/api/v1/banking/workspaces/{workspace_id}/projections` | `workspace:write` | Calculate deterministic 12-month financials (Revenue, COGS, OpEx, Payroll, Rent, Licensing, WC, P&L, Cash Flow) |
| `PATCH` | `/api/v1/banking/projections/{projection_id}/assumptions` | `workspace:write` | Edit assumptions (`user_provided`) and deterministically recalculate statements |
| `POST` | `/api/v1/banking/workspaces/{workspace_id}/readiness` | `workflow:execute` | Run 8-dimension KYB completeness scoring, 17-section business plan & banking package assembly |
| `GET` | `/api/v1/banking/workspaces/{workspace_id}/business-plan/pdf` | `workspace:read` | Download multi-page PDF export of the 17-section bank-ready business plan |
| `POST` | `/api/v1/banking/packages/{package_id}/approve` | `hitl:approve` | Record explicit HITL + partner integration approval before sandbox dispatch |
| `POST` | `/api/v1/banking/packages/{package_id}/submit` | `hitl:approve` | Re-validate HITL & partner approval; submit via sandbox adapter while blocking automated transactions |

---

## 8. UAE Tax & Regulatory Compliance Engine Endpoints (Phase 12)

| Method | Path | Permission | Purpose |
|---|---|---|---|
| `POST` | `/api/v1/compliance/workspaces/{workspace_id}/assess` | `workflow:execute` | Verify official sources, evaluate 6 domains (`corporate_tax`, `vat`, `ubo`, `aml_kyc`, `esr`, `licensing`), & populate compliance calendar |
| `GET` | `/api/v1/compliance/workspaces/{workspace_id}/assessments` | `workspace:read` | List preserved historical & current compliance assessments for workspace |
| `GET` | `/api/v1/compliance/workspaces/{workspace_id}/calendar` | `workspace:read` | List workspace compliance deadlines, responsible parties & reminder schedules |
| `POST` | `/api/v1/compliance/workspaces/{workspace_id}/calendar/notify` | `workspace:write` | Dispatch email and in-app notifications for upcoming compliance deadlines |
| `POST` | `/api/v1/compliance/changes/evaluate` | `compliance:review` | Evaluate a regulatory update across affected workspaces, emit alerts & preserve previous assessments |
