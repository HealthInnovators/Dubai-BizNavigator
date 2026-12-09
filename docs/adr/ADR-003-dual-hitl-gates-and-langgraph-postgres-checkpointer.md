# Architecture Decision Record 003: Dual Human-in-the-Loop (HITL) Gates & LangGraph PostgreSQL Checkpointer

- **Status:** Accepted
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect, Senior AI Engineer
- **Related Documents:** BRD (§5, §7), PRD (§4.2, §5), SRD (§3.3), Master Instructions (§3, §4, §5)

---

## 1. Context & Identified Gap

1. **Dual HITL Gates Requirement vs. Single-Gate Implementation:**
   - **BRD §5 & §7** and **SRD §3.3** explicitly mandate **two** distinct Human-in-the-Loop approval gates:
     - **Gate 1 — Jurisdiction Lock Approval:** After `licensing-strategist` and `regulatory-researcher` compare Mainland DET vs. Free Zones and write `/workspace/licensing_matrix.md`, execution MUST pause until the founder explicitly selects and locks the target jurisdiction (`Mainland_DET` vs. specific `FreeZone`).
     - **Gate 2 — Pre-Submission Payload & Banking Package Sign-off:** After `form-automation-agent`, `banking-readiness-agent`, and `compliance-auditor` generate `/workspace/registration_payload.json`, `/workspace/business_plan.md`, and `/workspace/compliance_checklist.md`, execution MUST pause until the founder explicitly authorizes external dispatch (authority registration payload and/or banking readiness package).
   - Currently, `DeepAgentsOrchestrator` only models a generic single-gate flow in its fallback and `ApproveHITLGateUseCase` only tracks `RegistrationPayload.hitl_approved`, without a `gate_type` (`jurisdiction_lock` vs `submission_signoff`) or `BankingReadinessPackage` approval state.
2. **In-Memory Checkpointer vs. Durable PostgreSQL Checkpointer:**
   - `DeepAgentsOrchestrator._init_checkpointer()` currently returns `MemorySaver()` with a comment noting `AsyncPostgresSaver.from_conn_string` context manager limitations. Process restarts lose all paused HITL graph states, violating SRD §8 ("100% thread recovery").
3. **Fake Fallback Execution Violation:**
   - `DeepAgentsOrchestrator.stream_subagents()` currently catches LLM exceptions and yields hardcoded simulated subagent events as if real analysis succeeded. This violates Master Instructions §5 & §6 (never fabricate outputs or present mock/fallback outputs as real execution).

## 2. Impact

- Single-gate workflows risk proceeding into form/MOA drafting for the wrong jurisdiction without founder lock-in.
- `MemorySaver()` breaks resumable HITL execution across container restarts or multi-worker deployments.
- Silent fallback simulation violates truthfulness and compliance safety guarantees.

## 3. Decision

1. **Explicit Two-Gate LangGraph State Machine:**
   - Model `gate_status` (`NONE`, `AWAITING_GATE_1_JURISDICTION`, `GATE_1_APPROVED`, `AWAITING_GATE_2_SUBMISSION`, `GATE_2_APPROVED`, `REJECTED`) in LangGraph workflow state and database `hitl_gates` table.
   - `POST /v1/sessions/{session_id}/approve` accepts `gate_id`, `gate_type`, `decision` (`approve` | `reject` | `request_edits`), `selected_jurisdiction` (for Gate 1), and explicit attestation boolean (`authorized_by_user: true`).
2. **Lifecycle-Managed `AsyncPostgresSaver`:**
   - Initialize `AsyncPostgresSaver` backed by an `psycopg_pool.AsyncConnectionPool` managed cleanly inside FastAPI `lifespan` startup/shutdown, with `checkpointer.setup()` run at startup/migration.
   - Scope LangGraph `thread_id` deterministically as `{tenant_id}:{session_id}` to prevent cross-tenant thread collisions.
3. **Fail-Closed Error Handling:**
   - Remove fake/hardcoded success fallbacks from `DeepAgentsOrchestrator`. On upstream LLM/tool failure, emit structured `agent_error` telemetry and SSE error events while preserving checkpointed state for safe retry.

## 4. Consequences

- **Positive:** 100% durable HITL pauses across server restarts, full adherence to BRD/SRD dual-gate flows, and zero fabricated regulatory or financial outputs.
- **Negative:** Requires running PostgreSQL (or test-scoped `AsyncPostgresSaver` / integration test container) for full HITL resumption verification.
