# Dubai BizNavigator — Security, Privacy & Guardrails Design

- **Version:** 1.0
- **Date:** 2026-12-08
- **Standards Alignment:** UAE Federal Decree-Law No. 45 of 2021 (PDPL), Create AI Agents Championship Privacy Rules, OWASP Top 10 for LLM Applications

---

## 1. Critical Workflow & Compliance Restrictions (Non-Negotiable)

Per Master Project Instructions (§5) and BRD §5:
1. **No Licensed Legal/Tax Representation:** All outputs must display an explicit advisory disclaimer clarifying BizNavigator is an intelligent preparation and compliance co-pilot, not a licensed UAE law firm or registered FTA tax agent.
2. **No Unauthorized External Writes:** Zero trade license applications, government portal submissions, fee payments, or bank applications may execute without explicit cryptographic/session-authenticated **Human-in-the-Loop (HITL)** confirmation (`authorized_by_user == True`).
3. **No Fabrication:** Never invent DET activity codes, fee numbers, government circulars, or bank eligibility approvals. Sandboxed integrations MUST explicitly tag responses with `"sandbox": true` and never masquerade as live DET/bank approvals.

---

## 2. Multi-Tenant Isolation & Identity Architecture

### 2.1 Authentication & Authorization
- **OAuth2 / JWT Bearer Tokens:** Short-lived access tokens (`15m`, signed RS256/HS256) carrying mandatory claims: `sub` (`user_id`), `tenant_id`, `role` (`founder` | `advisor` | `admin`), `jti`.
- **RBAC Enforcement:** FastAPI dependencies validate both route ownership (`workspace.tenant_id == token.tenant_id`) and role permissions before dispatching agent workflows or HITL approvals.

### 2.2 Three-Tier Tenant Data Isolation
1. **Database Kernel Level (PostgreSQL RLS):** Every query executes inside a transaction setting `SET LOCAL app.current_tenant_id = '<uuid>'` with `FORCE ROW LEVEL SECURITY`.
2. **Orchestrator & VFS Level:** LangGraph checkpoint threads are keyed `{tenant_id}:{session_id}` and VFS/S3 paths are prefixed `tenants/{tenant_id}/workspaces/{workspace_id}/`.
3. **Vector & Telemetry Level:** Mem0 memories filter strictly by `tenant_id` metadata; Langfuse traces isolate dashboards using `propagate_attributes(user_id=tenant_id, session_id=workspace_id)`.

---

## 3. Replaceable Guardrails Adapter Architecture (NVIDIA NeMo Guardrails + Pydantic v2)

```mermaid
flowchart LR
    UserMsg["User Prompt / Payload"] --> InputRail["1. Input Rail<br/>(NeMo Guardrails + Regex)"]
    InputRail -->|Blocked| Reject400["HTTP 400 / Security Audit Event"]
    InputRail -->|Clean & Redacted| AgentOrch["DeepAgents Orchestrator"]
    AgentOrch --> ToolRail["2. Tool-Call Rail<br/>(Allowlist + Domain + HITL Check)"]
    ToolRail -->|Unauthorized| BlockTool["Block Execution & Audit"]
    ToolRail -->|Permitted| ToolExec["Execute Tool"]
    ToolExec --> AgentOrch
    AgentOrch --> OutputRail["3. Output Rail<br/>(PII Zero-Leak + Citations + Disclaimer + Pydantic v2)"]
    OutputRail -->|Failed| AuditRetry["Remediate / Fail Closed"]
    OutputRail -->|Verified| ClientStream["SSE Stream to Client"]
```

### 3.1 Adapter Abstraction (`GuardrailsPort`)
Defined in `backend/app/domain/ports.py` so NVIDIA NeMo Guardrails can be replaced without modifying `domain/` or `application/`:
- `validate_input(text, context)`
  - Blocks jailbreaks, system-prompt extraction attempts, and cross-tenant instruction injections.
  - Scans and masks raw PII before LLM prompt assembly.
- `validate_tool_call(agent_name, tool_name, args, context)`
  - Enforces per-subagent tool allowlists (e.g., `compliance-auditor` cannot invoke `write_file`).
  - Blocks Tavily search domains outside the official UAE portal allowlist.
  - Blocks external submission tools unless `HITLGate.status == APPROVED`.
- `validate_output(agent_name, output_text, structured_payload, context)`
  - Validates JSON conformance via **Pydantic v2** (`LicensingRecommendation`, `RegistrationPayload`, `BankingReadinessPackage`).
  - Enforces mandatory official citation URLs on regulatory/licensing outputs.
  - Verifies zero leaked PII patterns and ensures mandatory non-legal-representation disclaimer presence.

---

## 4. PII Redaction & Telemetry Sanitization

All LLM payloads, Mem0 vector writes, S3 metadata, and Langfuse traces pass through deterministic redaction (`LangfuseObservabilityAdapter.mask_pii` + Guardrails PII check):

| Sensitive Pattern | Detection Rule | Replacement Token |
|---|---|---|
| UAE Emirates ID | `\b784-?\d{4}-?\d{7}-?\d{1}\b` | `[REDACTED_EMIRATES_ID]` |
| UAE & International IBAN | `\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b` | `[REDACTED_IBAN]` |
| Passport Numbers | Contextual labeled & format regex (`\b[A-PR-WY][0-9]{7,8}\b`) | `[REDACTED_PASSPORT]` |
| API Secrets / Tokens | `\b(?:sk|pk)-(?:lf-)?[a-zA-Z0-9_\-]{20,}\b\|Bearer\s+...` | `[REDACTED_API_KEY]` |
| Founder KYC References | Never store raw passport scans in LLM context | Hashed opaque `founder_kyc_hashes` |

- **Telemetry Exclusion:** `LANGSMITH_TRACING=false` and `LANGSMITH_OTEL_ENABLED=false` are hardcoded in `Settings` and tested in CI to eliminate unmonitored third-party OTLP exfiltration.
- **No Training Guarantee:** All LLM provider headers/configs explicitly opt out of foundation model training retention.

---

## 5. Transport, Storage Encryption & Immutable Audit Trails

- **In Transit:** TLS 1.3 enforced at Kubernetes Ingress / Reverse Proxy; HSTS enabled; corporate banking partner calls configured for **mTLS + OAuth2 Bearer**.
- **At Rest:** PostgreSQL volumes & S3 buckets encrypted with **AES-256** (KMS-managed keys in UAE region). Passwords hashed with `argon2id` / `bcrypt`.
- **Immutable Audit Logs (`audit_logs`):** Append-only PostgreSQL table (no `UPDATE`/`DELETE` grants for app user) capturing every login, session creation, jurisdiction lock (Gate 1), submission authorization (Gate 2), banking webhook verification, regulatory alert dispatch, and guardrail block alongside `langfuse_trace_id`.
