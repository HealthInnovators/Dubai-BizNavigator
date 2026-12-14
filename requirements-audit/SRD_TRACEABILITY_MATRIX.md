# SRD Traceability Matrix

> **Source**: External `Dubai BizNavigator — System Requirements Document (SRD).docx` (Draft v1.0, Nov 2026)\
> **Target Codebase**: `dev` (`ba54cec`)

## 1. System Architecture & Interface Directory (INT-01 to INT-06)

| SRD Spec | Requirement | Actual Implementation (`ba54cec`) | Status |
|---|---|---|---|
| **Layer 1: Presentation** | Next.js, Tailwind CSS, EventSource Client | `apps/frontend/` (Next.js 15.3.3, React 19, Tailwind CSS) | ✅ **Aligned** |
| **Layer 2: API Gateway** | FastAPI, AsyncIO, Pydantic v2, OAuth2/JWT, rate limiting | `apps/backend/app/main.py`, `auth.py`, Redis rate limiting | ✅ **Aligned** |
| **Layer 3: Agentic Execution** | `deepagents`, LangGraph, VFS, 5 subagents | `app/agents/`, `app/workflows/setup_graph.py` | ✅ **Aligned** |
| **Layer 4: Persistence & Memory** | PostgreSQL checkpointer, S3, Vector Store | `AsyncPostgresSaver`, `boto3` S3/MinIO, `pgvector` | ✅ **Aligned** |
| **Layer 5: Integration & Obs** | `tavily-python`, Banking Adapters, Langfuse | `app/tools/regulatory_tools.py`, `app/banking/adapters.py`, `app/observability/` | ✅ **Aligned** |
| **INT-01..INT-04** | `/v1/sessions`, `/v1/sessions/{id}/messages`, `/approve`, `/workspaces/{id}/artifacts` | **Migrated** to `/api/v1/workflows`, `/api/v1/stream`, `/api/v1/workspaces`, `/api/v1/registration` | ⚠️ **Path prefix & resource names evolved** |
| **INT-05: Banking** | OAuth2 + mTLS, `Idempotency-Key`, 5 retries, HMAC-SHA256 | `app/banking/adapters.py` | ⚠️ **mTLS requires runtime/infra verification** |
| **INT-06: Regulatory Search** | `tavily-python` domain-whitelisted (`dubaidet.gov.ae`, `investindubai.gov.ae`, `dmcc.ae`, etc.) | `OFFICIAL_UAE_DOMAINS` in `app/tools/regulatory_tools.py` | ✅ **Aligned** |

## 2. Security, Performance & CI/CD

- **RLS & Tenant Isolation**: Implemented via `f78691db4e0b_initial_schema_and_rls.py` (`dbn_app` role).
- **Prompt Injection Defense**: Implemented in `app/guardrails/nemo_adapter.py` + `config/guardrails/policies/`.
- **CI/CD Quality Gate**: SRD §9.3 specifies `ruff`, `mypy`, `pytest`, and 50-case Langfuse eval (`>= 95.0%`). Actual `.github/workflows/ci.yml` implements an 8-stage pipeline with **56-scenario** evals.
- **Performance SLAs** (`<= 30s` initial, `<= 90s` full, `99.9%` uptime, `RPO <= 1hr / RTO <= 2hrs`): **Untested at runtime**.
