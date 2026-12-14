# Detailed Requirements Gap Analysis (`dev` at `ba54cec`)

> **Note**: All runtime-dependent behaviors are marked as requiring runtime verification; no tests were executed.

## 1. Business & Functional Requirements Gaps

| Req ID | Requirement | Source-Code Evidence | Gap / Limitation |
|---|---|---|---|
| **BR-1 / FR-1** | Jurisdiction & Licensing Advisory | `apps/backend/app/licensing/`, `app/agents/subagents/licensing_strategist.py` | Live LLM + Tavily accuracy (`>= 95%`) unverified at runtime. |
| **BR-2 / FR-2** | Form Preparation & HITL | `apps/backend/app/registration/`, `app/workflows/setup_graph.py` | Direct government portal write-APIs are not connected (sandboxed/payload generation only, per BRD §9 API Access Risk). |
| **BR-3 / FR-3** | Regulatory Monitoring | `apps/backend/app/regulatory/`, `app/workers/` | Background worker scheduling and live portal polling require runtime verification. |
| **BR-4 / FR-4** | Corporate Banking Readiness | `apps/backend/app/banking/adapters.py`, `business_plan.py` | Banking partner APIs operate in sandbox/mock mode; mTLS not verified. |
| **BR-5 / BR-6** | Security, Langfuse & Citations | `app/observability/`, `app/guardrails/nemo_adapter.py` | UAE VPC Langfuse hosting is deployment-dependent; `config.py` defaults to `https://cloud.langfuse.com`. |
| **Process-Local State** | Durable Workflow Execution | `apps/backend/app/workflows/engine.py` (`self._jobs`, `self._tasks`) | `AgentExecutionEngine` stores in-flight job metadata and `asyncio.Task` handles in process-local dicts, limiting multi-worker horizontal scaling. |
| **Email Delivery** | Auth Verification / Reset Emails | `apps/backend/app/integrations/email.py` | Logging-only email adapter in local/dev; requires SMTP/provider integration for production. |
