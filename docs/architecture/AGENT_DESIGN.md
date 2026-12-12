# Dubai BizNavigator — Multi-Agent Orchestration Design

- **Version:** 2.0
- **Date:** 2026-12-08
- **Runtime:** LangChain DeepAgents (`create_deep_agent`) on LangGraph StateGraph + `AsyncPostgresSaver`
- **Telemetry:** Langfuse SDK v3+ (`CallbackHandler` + `@observe` + `propagate_attributes`)
- **Memory:** Mem0 (`MemoryPort` / `Mem0MemoryAdapter`)

---

## 1. Agent Interaction Diagram (Coordinated Dual-Gate Workflow)

The five specialized subagents do **not** act as independent chatbots. They operate under a strict LangGraph state machine controlled by the root orchestrator with Virtual Filesystem (VFS) state passing, Guardrails validation, Mem0 tenant memory, and **two mandatory Human-in-the-Loop (HITL) interrupts**.

```mermaid
sequenceDiagram
    autonumber
    actor Founder as International Entrepreneur
    participant API as FastAPI + Guardrails Input Rail
    participant Mem0 as Mem0 (Tenant-Isolated)
    participant Orch as Root Orchestrator (DeepAgents)
    participant Strat as 1. licensing-strategist
    participant Reg as 2. regulatory-researcher
    participant Form as 3. form-automation-agent
    participant Bank as 4. banking-readiness-agent
    participant Audit as 5. compliance-auditor (Read-Only)
    participant PG as AsyncPostgresSaver

    Founder->>API: Submit StartupProfile + Prompt (POST /v1/sessions/{id}/messages)
    API->>API: Input Rail (NeMo Guardrails: prompt-injection + PII check)
    API->>Mem0: Retrieve tenant preferences & watchlists (PII-free)
    Mem0-->>API: Prior tenant context
    API->>Orch: Start LangGraph thread_id="{tenant_id}:{session_id}"

    rect rgb(25, 35, 55)
        Note over Orch,Audit: Phase A: Jurisdiction Strategy & Grounding Verification
        Orch->>Strat: Delegate with /workspace/startup_profile.json
        Strat->>Reg: Request verified DET / Free Zone rules & tax thresholds
        Reg->>Reg: Tavily Search (whitelisted domains only) + Tool-Call Guardrail
        Reg-->>Strat: Grounded rules + official URLs
        Strat->>Orch: Write /workspace/licensing_matrix.md
        Orch->>Audit: Pre-Gate 1 Citation & Accuracy Audit
        Audit-->>Orch: Audit Verdict [APPROVED | CHANGES_REQUIRED]
    end

    rect rgb(60, 30, 45)
        Note over Orch,PG: HITL GATE 1 — Jurisdiction Lock Interrupt
        Orch->>PG: Persist checkpoint snapshot (GATE_1_JURISDICTION_LOCK)
        Orch-->>Founder: SSE event: hitl_interrupt (gate_type="jurisdiction_lock", licensing_matrix)
    end

    Founder->>API: Approve Target Jurisdiction (POST /v1/sessions/{id}/approve)
    API->>Orch: Command(resume={gate: 1, selected_authority, authorized: true})
    Orch->>PG: Restore checkpoint

    rect rgb(20, 50, 40)
        Note over Orch,Audit: Phase B: Registration Payload, Banking Dossier & Audit
        Orch->>Form: Formulate trade names, activity codes & MOA inputs
        Form->>Orch: Write /workspace/registration_payload.json
        Orch->>Bank: Fetch KYC/KYB checklist + draft 12m plan
        Bank->>Orch: Write /workspace/business_plan.md & /workspace/compliance_checklist.md
        Orch->>Audit: Read-Only Critique (Citations, Schema Completeness, Zero-PII, Grounding)
        Audit-->>Orch: Audit Report & Score [0-100]
    end

    rect rgb(60, 40, 20)
        Note over Orch,PG: HITL GATE 2 — Pre-Submission Payload & Banking Sign-Off
        Orch->>PG: Persist checkpoint snapshot (GATE_2_SUBMISSION_SIGNOFF)
        Orch-->>Founder: SSE event: hitl_interrupt (gate_type="submission_signoff", payload + package)
    end

    Founder->>API: Explicit Final Authorization (POST /v1/sessions/{id}/approve)
    API->>Orch: Command(resume={gate: 2, authorized: true})
    Orch->>PG: Restore checkpoint & persist artifacts to S3 / PostgreSQL
    Orch->>Mem0: Index PII-scrubbed setup decisions for future sessions
    Orch-->>Founder: SSE event: stream_complete (Verified artifacts & audit trail)
```

---

## 2. Subagent Roster, Permissions, Contracts & Execution Limits

### 2.0 Root Orchestrator (`biznavigator-orchestrator`)
- **Framework:** `deepagents.create_deep_agent` on LangGraph with `AsyncPostgresSaver`.
- **Scope:** Plans workflow phases, enforces dual HITL checkpoints, delegates to the 5 specialists, streams `agent_progress` and structured UI events over SSE, and triggers Mem0 / S3 persistence upon completion.
- **Execution Limits:** `recursion_limit = 35`, `max_wall_time_seconds = 90`, `max_retries_per_step = 2`.
- **Fail-Closed Policy:** On unrecoverable LLM/tool failure, halts with `agent_error` telemetry and preserves last valid LangGraph checkpoint (never emits fabricated success results).

### 2.1 Subagent 1: `licensing-strategist`
- **Responsibility:** Analyzes `StartupProfile` (`uae_local_trade`, `visa_quota_needed`, `office_preference`, `revenue_model`, capital) and compares **Dubai Mainland (DET Normal vs. Instant Licence, 100% foreign ownership)** vs. **Free Zones (DMCC, DIFC, DIC, IFZA, Dubai CommerCity)** including mainland trading restrictions and branch/distributor options.
- **Allowed Tools:** `read_file` (`/workspace/*`), `write_file` (`/workspace/licensing_matrix.md`), `request_regulatory_lookup` (delegated query). No network write tools, no banking tools.
- **Input Schema:** `StartupProfile` + Mem0 context + grounded regulatory snippets.
- **Output Schema:** `list[LicensingRecommendation]` (Pydantic v2 validated: `estimated_cost_aed_max >= min`, non-empty official `source_urls`) + `/workspace/licensing_matrix.md`.
- **Execution Limits:** Max 6 tool calls, 25s timeout.
- **Handoff Contract:** Hands `/workspace/licensing_matrix.md` to `compliance-auditor` and **Gate 1 (`jurisdiction_lock`)**.

### 2.2 Subagent 2: `regulatory-researcher`
- **Responsibility:** Performs real-time retrieval over domain-whitelisted UAE official portals (`dubaidet.gov.ae`, `investindubai.gov.ae`, `dmcc.ae`, `dubaichamberdigital.com`, `difc.ae`, `tax.gov.ae`, `moec.gov.ae`, `adgm.com`) for activity codes, Corporate Tax (9% / 0% QFZP / AED 3M Small Business Relief), VAT (5%, AED 375k / 187.5k), ESR, UBO (Cabinet Resolution 109/2020), AML/goAML, and special external approvals (VARA, CBUAE, KHDA, DHA, TDRA, SIRA).
- **Allowed Tools:** `search_uae_regulations` (`TavilyRegulatorySearchAdapter` with enforced domain allowlist), `query_regulatory_vector_index` (`pgvector`), `read_file` (`/workspace/*`). **Denied:** write access to `/workspace/registration_payload.json` or external submission tools.
- **Input Schema:** `RegulatoryQuery(query, jurisdiction, activity_keywords)`.
- **Output Schema:** `list[RegulatoryCitation(title, url, authority, snippet, retrieved_at)]`. Must pass domain-whitelist verification.
- **Execution Limits:** Max 5 Tavily searches per turn, `max_results=5`, 20s timeout.

### 2.3 Subagent 3: `form-automation-agent`
- **Responsibility:** Transforms `/workspace/startup_profile.json` and the **Gate 1 locked jurisdiction** into `/workspace/registration_payload.json` containing >=3 compliant trade name candidates, DET/FreeZone activity codes, Normal vs. Instant Licence parameters, shareholding breakdown, and MOA inputs. Never fabricates missing KYC/passport fields—flags missing items explicitly.
- **Allowed Tools:** `read_file` (`/workspace/*`), `write_file` (`/workspace/registration_payload.json`), `prepare_hitl_gate_2` (triggers LangGraph interrupt). **Denied:** direct government portal HTTP calls or fee payments.
- **Input Schema:** `StartupProfile` + locked `LicensingRecommendation`.
- **Output Schema:** `RegistrationPayload` (`hitl_approved=False` until Gate 2 authorization).
- **Execution Limits:** Max 5 tool calls, 20s timeout.

### 2.4 Subagent 4: `banking-readiness-agent`
- **Responsibility:** Queries corporate banking requirements via `BankingWorkflowPort`, generates 5-section investor/bank-grade `/workspace/business_plan.md` (Executive Summary, UAE Market Entry, Source of Funds, Counterparties/Transaction Volumes, 12-Month Projections), builds `/workspace/compliance_checklist.md`, and calculates readiness score `[0.0–100.0]`.
- **Allowed Tools:** `fetch_kyc_checklist` (read-only), `evaluate_banking_eligibility` (read-only), `read_file` (`/workspace/*`), `write_file` (`/workspace/business_plan.md`, `/workspace/compliance_checklist.md`), `prepare_banking_submission_gate` (Gate 2 HITL interrupt). **Denied:** executing `submit_readiness_package` before `hitl_approved=True`.
- **Input Schema:** `StartupProfile` + `RegistrationPayload` + `bank_partner_id`.
- **Output Schema:** `BankingReadinessPackage`.
- **Execution Limits:** Max 6 tool calls, 30s timeout.

### 2.5 Subagent 5: `compliance-auditor` (Critique Subagent)
- **Responsibility:** Independent read-only critic inspecting all workspace artifacts prior to Gate 1 and Gate 2. Verifies:
  1. Every fee, rule, and recommendation has valid inline official `[Source](URL)` links.
  2. Business plan, MOA inputs, and compliance checklists satisfy completeness rules without placeholders.
  3. Zero fabricated claims, unauthorized legal/tax guarantees, or unredacted PII (Emirates IDs, Passports, IBANs, API keys).
- **Allowed Tools:** `read_file` (`/workspace/*`), `record_audit_verdict`. **Filesystem Sandbox:** `FilesystemPermission(operations=["write", "edit"], paths=["/workspace/*", "/*"], mode="deny")`.
- **Input Schema:** Paths to workspace artifacts + expected citations.
- **Output Schema:** `ComplianceAuditReport(verdict="APPROVED"|"CHANGES_REQUIRED", quality_score, citation_integrity, schema_completeness, pii_clean, findings)`.
- **Execution Limits:** Max 5 tool calls, 20s timeout. If `verdict == "CHANGES_REQUIRED"`, orchestrator loops back once (max 1 self-correction cycle) before surfacing failure or Gate.

---

## 3. Virtual Filesystem (VFS) Workspace Contract

Each execution session isolates VFS objects under `/tenants/{tenant_id}/{session_id}/workspace/`:

| VFS Path | Producer | Consumers | Format / Validator |
|---|---|---|---|
| `/workspace/startup_profile.json` | Intake / Use Case | All 5 subagents | `StartupProfile` (Pydantic v2) |
| `/workspace/licensing_matrix.md` | `licensing-strategist` | `compliance-auditor`, UI Presenter, `form-automation-agent` | Markdown + inline `[Source](URL)` |
| `/workspace/registration_payload.json` | `form-automation-agent` | `compliance-auditor`, Gate 2 HITL, `banking-readiness-agent` | `RegistrationPayload` (Pydantic v2) |
| `/workspace/business_plan.md` | `banking-readiness-agent` | `compliance-auditor`, S3 PDF Export, UI Presenter | 5-section Markdown |
| `/workspace/compliance_checklist.md` | `regulatory-researcher` + `banking-readiness-agent` | `compliance-auditor`, UI Presenter | Structured Markdown checklist |
