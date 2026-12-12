# Commit-by-Commit Analysis (`184a9c6..18debaf`)

---

## Commit 1: `36a51c6`

- **Hash**: `36a51c662fbcb18402bca5a135ec0dad4eabcd6f`
- **Author / Date**: Kalyan Kalwa — `Wed Dec 9 06:52:19 2026 +0530`
- **Message**: `feat: implement complete Dubai BizNavigator platform (Phases 0-17)`
- **Scope**: 481 files changed, +68,829 insertions, -21,784 deletions

### Major Changes
- **Deleted legacy structure**: Removed `backend/`, `frontend/`, `marketing-site/` (121 files).
- **Created `apps/backend/`**: Modular monolith with FastAPI `0.135+`, SQLAlchemy 2.0 async, Alembic (9 migrations), `pgvector`, Redis, S3/MinIO, `pyjwt` + `pwdlib[argon2]`, `deepagents`, `langgraph-checkpoint-postgres`, `mem0ai`, `nemoguardrails`, `langfuse>=5.2.0`, `tavily-python`, `structlog`.
- **Created `apps/frontend/`**: Next.js 15.3.3 + React 19 + TypeScript + Tailwind CSS + TanStack Query + React Hook Form + Zod.
- **Created `infrastructure/` & `scripts/`**: Multi-service Dockerfiles (`backend.Dockerfile`, `agent-worker.Dockerfile`, `monitor-worker.Dockerfile`, `frontend.Dockerfile`), `scripts/init_db.py`, updated `docker-compose.yml` and `.github/workflows/ci.yml`.

### Key Features Introduced
- Multi-tenant PostgreSQL schema with Row-Level Security (RLS) (`f78691db4e0b_initial_schema_and_rls.py`)
- JWT authentication, Argon2 password hashing, RBAC, invitations, and workspace sharing (`f7640d310a1c_auth_rbac_invitations_and_sharing.py`)
- UAE Regulatory Research Engine with `pgvector` (`a187e1cacae9_uae_regulatory_research_engine.py`)
- Licensing Strategist (`a8fcd3cde772`), Registration Automation (`f2316f14be79`), Corporate Banking (`5305fc2e0923`), Compliance Engine (`0b3630b47751`), External Integrations (`ef9424246c0e`), Mem0 Governance (`d279b3583087`)
- NeMo Guardrails (`apps/backend/app/guardrails/nemo_adapter.py`) + PII detector
- LangGraph `AsyncPostgresSaver` checkpointer (`apps/backend/app/workflows/checkpointer.py`)

### Breaking Changes & Risks
- Complete directory and package layout change (`backend/` → `apps/backend/`, `frontend/` → `apps/frontend/`).
- API prefix standardized to `/api/v1/*` (legacy `/v1/*` routes removed).
- Frontend completely rewritten; `@a2ui/*` packages removed.

---

## Commit 2: `c1f53af`

- **Hash**: `c1f53af8761a0fbabe3e321a82cbe4d8df3444a2`
- **Author / Date**: Kalyan Kalwa — `Wed Dec 9 13:19:59 2026 +0530`
- **Message**: `feat(marketing): build Next.js marketing website with SEO, trust/legal pages, lead capture, and QA suite`
- **Scope**: 105 files changed, +17,717 insertions

### Major Changes
- Created `apps/marketing/` using Next.js 15.3.3, React 19, TypeScript, Tailwind CSS, Zod.
- Added pages: `/`, `/about`, `/ai-agents`, `/business-setup`, `/contact`, `/cookies`, `/disclaimer`, `/how-it-works`, `/platform`, `/privacy`, `/resources`, `/resources/[slug]`, `/security`, `/start`, `/terms`.
- Added Next.js API routes: `/api/contact`, `/api/health`, `/api/leads`.
- Added `apps/marketing/tests/*.test.mjs` QA test suite.

### Risks / Verification Needed
- Marketing lead capture API routes (`/api/leads`, `/api/contact`) need runtime verification for persistence/email delivery.

---

## Commit 3: `18debaf`

- **Hash**: `18debaf3dfa62d852cca1ce9f0178fda9a13f6b0`
- **Author / Date**: Kalyan Kalwa — `Thu Dec 10 05:58:51 2026 +0530`
- **Message**: `fix(frontend): clarify organization vs business workspace onboarding UX`
- **Scope**: 1 file changed, +108 insertions, -62 deletions

### Major Changes
- Refined organization vs. business workspace onboarding UX in `apps/frontend/`.
- No backend, database, or dependency changes.
