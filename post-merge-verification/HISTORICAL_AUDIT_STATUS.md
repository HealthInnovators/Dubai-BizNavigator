# Historical Audit Status

This report summarizes the post-merge status of the findings from `audit-reports/` (originally audited at `184a9c6`) on the merged `dev` branch (`ba54cec`).

| Finding | Original Severity | Post-Merge Status | Evidence |
|---|---|---|---|
| **M-01 / SA-01**: Unauthenticated workspace boundary | P0 / High | **Addressed in source; requires runtime verification** | `auth.py`, `organizations.py`, `workspaces.py`, RLS migrations (`f78691db4e0b`, `f7640d310a1c`) |
| **M-02 / SA-03, SA-04**: Secret handling & DSN logging | P1 / High | **Partially addressed** | `main.py` no longer logs `DATABASE_URL`; `config.py` still has dev defaults (`JWT_SECRET_KEY`, `<REDACTED_DATABASE_CREDENTIAL>`) |
| **M-03 / SA-02**: HITL approval integrity | P1 / High | **Requires runtime verification** | Replaced by `workflows/` + `registration/` + `AsyncPostgresSaver` |
| **M-04**: Intake & export contract mismatch | P1 / High | **Architecturally replaced** | Replaced by Next.js 15 (`apps/frontend/`) + Pydantic schemas |
| **M-05**: In-memory DB & `MemorySaver` | P1 / High | **Addressed in source; requires runtime verification** | SQLAlchemy 2.0 + Alembic (9 migrations) + `AsyncPostgresSaver` |
| **M-06 / SA-10**: Dependency & build provenance | P1 / High | **Addressed in source** | `uv.lock` + `package-lock.json` + `uv sync --locked` in CI |
| **M-07**: Truthful execution & observability | P1 / High | **Requires runtime verification** | `observability/middleware.py`, `mask_telemetry_payload`, 56-case evals |
| **M-08**: End-to-end acceptance evidence | P1 / High | **Requires runtime verification** | 8-stage CI pipeline defined; local tests not yet executed |
| **SA-P05**: Permissive CORS (`allow_methods=["*"]`, `allow_headers=["*"]`) | Medium | **Unresolved** | Still present in `apps/backend/app/main.py` |
