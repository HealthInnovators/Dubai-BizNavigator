# Architecture Comparison: Original (`184a9c6`) vs Upstream (`18debaf`)

| Dimension | Original (`184a9c6`) | Upstream (`18debaf`) | Status |
|---|---|---|---|
| **1. Repository Organization** | Root `backend/`, `frontend/`, `marketing-site/` | Monorepo `apps/backend/`, `apps/frontend/`, `apps/marketing/`, `infrastructure/`, `scripts/`, `docs/` | **Replaced** |
| **2. Backend Architecture** | Clean Architecture (`domain/`, `application/`, `infrastructure/`, `interfaces/`) | Modular Monolith (`api/`, `agents/`, `banking/`, `compliance/`, `core/`, `database/`, `guardrails/`, `integrations/`, `licensing/`, `memory/`, `models/`, `observability/`, `registration/`, `regulatory/`, `repositories/`, `schemas/`, `services/`, `tools/`, `workers/`, `workflows/`) | **Replaced / Expanded** |
| **3. Frontend Architecture** | Vanilla JS + Vite + `@a2ui/web_core` + Lit + DOMPurify | Next.js 15.3.3 + React 19 + TypeScript + Tailwind CSS + TanStack Query + React Hook Form + Zod | **Replaced** |
| **4. Marketing Website** | Vanilla JS + Vite (`marketing-site/`) | Next.js 15.3.3 + React 19 + TypeScript (`apps/marketing/`) with API routes & SEO | **Replaced** |
| **5. Database Architecture** | `PostgresBusinessProfileRepository` using **in-memory Python dicts**; no Alembic | SQLAlchemy 2.0 async + Alembic (9 migrations) + PostgreSQL 16 + `pgvector` + Row-Level Security (RLS) | **Replaced (Real DB)** |
| **6. Authentication** | None | JWT (`pyjwt[crypto]`) + Argon2 (`pwdlib[argon2]`), email verification, password reset, OIDC config | **Newly Introduced** |
| **7. Authorization & RBAC** | None | Role-Based Access Control (RBAC), organization memberships, invitations, workspace sharing | **Newly Introduced** |
| **8. Tenant Isolation** | `tenant_id` string in request body/metadata only; no enforcement | PostgreSQL RLS (`dbn_app` non-superuser role) + principal-to-workspace ownership checks | **Newly Introduced** |
| **9. API Architecture** | `/health`, `/api/v1/*` (legacy), `/v1/*` (workflow) | Unified `/health` and `/api/v1/*` with 15 domain routers (`auth`, `organizations`, `workspaces`, `memory`, `guardrails`, `observability`, `regulatory`, `licensing`, `registration`, `banking`, `compliance`, `integrations`, `workflows`, `stream`, `health`) | **Replaced / Expanded** |
| **10. AI Agent Architecture** | `DeepAgentsOrchestrator` + 5 subagents; silent hardcoded fallback on LLM error | `apps/backend/app/agents/` with contracts, controls, VFS, orchestrator, and 5 subagents | **Expanded** |
| **11. LangGraph Workflows** | `MemorySaver()` in-memory checkpointer | `AsyncPostgresSaver` (`langgraph-checkpoint-postgres>=3.2.1`) via `checkpointer_manager` | **Upgraded** |
| **12. HITL Mechanisms** | `submit_registration_to_authority` `interrupt()` + `/v1/sessions/{id}/approve` | `apps/backend/app/workflows/` + `registration` / `workflows` / `stream` endpoints | **Retained / Expanded** |
| **13. Langfuse Observability** | `langfuse>=2.50.0` + `LangfuseObservabilityAdapter` + `LANGSMITH_TRACING=false` | `langfuse>=5.2.0` + `observability_request_middleware` + `mask_telemetry_payload` + `structlog` | **Upgraded** |
| **14. Mem0 Memory** | Not present | `mem0ai>=2.2.1` + `apps/backend/app/memory/` + `d279b3583087_mem0_governance_and_retention.py` | **Newly Introduced** |
| **15. NeMo Guardrails** | Not present | `nemoguardrails>=0.25.0` + `apps/backend/app/guardrails/` + `config/guardrails/policies/` | **Newly Introduced** |
| **16. Regulatory Research & RAG** | `TavilyRegulatorySearchAdapter` (no vector DB) | `pgvector` + `a187e1cacae9_uae_regulatory_research_engine.py` + `apps/backend/app/regulatory/` | **Expanded** |
| **17. Licensing Workflows** | `licensing_strategist.py` subagent only | Dedicated `apps/backend/app/licensing/` module + Alembic table + `/api/v1/licensing` | **Expanded** |
| **18. Registration Automation** | `form_automation_agent.py` subagent only | Dedicated `apps/backend/app/registration/` module + Alembic table + `/api/v1/registration` | **Expanded** |
| **19. Corporate Banking** | `CorporateBankingAdapter` (sandbox mode) | Dedicated `apps/backend/app/banking/` module + Alembic table + `/api/v1/banking` | **Expanded** |
| **20. Compliance Engine** | `compliance_auditor.py` subagent only | Dedicated `apps/backend/app/compliance/` module + Alembic table + `/api/v1/compliance` | **Expanded** |
| **21. External Integrations** | Tavily + Banking API (hardcoded) | `apps/backend/app/integrations/connectors/` + Redis + S3/MinIO (`boto3`) + registry migration | **Expanded** |
| **22. Testing Infrastructure** | `pytest` (unit + 1 integration); 0 frontend tests; 10 eval cases | `pytest` + `pytest-cov` + `mypy --strict` + RLS/security/adversarial suites + 56-scenario evals + `node --test` for frontend & marketing | **Expanded** |
| **23. Deployment Architecture** | `docker-compose.yml` (3 services) + `vercel.json` | Multi-worker Dockerfiles (`backend`, `agent-worker`, `monitor-worker`, `frontend`), `pgvector`, Redis, MinIO | **Expanded** |
| **24. CI/CD** | 2 jobs (`backend-quality-and-evals`, `frontend-build`) | 8-stage pipeline (lint, mypy, unit, integration/RLS, security/adversarial, 56-case evals, Docker+Trivy, staging) | **Expanded** |
| **25. Documentation** | Root `README.md`, `ARCHITECTURE.md`, `API_REFERENCE.md`, `IMPLEMENTATION_GUIDE.md` | `docs/` directory + `audit-reports/` (on `dev`) | **Reorganized** |
