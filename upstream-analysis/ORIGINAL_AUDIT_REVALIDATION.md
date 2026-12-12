# Original Audit Findings Revalidation (`184a9c6` → `18debaf`)

This report maps the highest-priority findings from `audit-reports/MASTER_AUDIT_REPORT.md` and `audit-reports/SECURITY_AUDIT.md` against the upstream `origin/main` (`18debaf`) implementation.

---

## Revalidation Matrix

| Original ID | Original Severity | Original Finding | Upstream Evidence (`origin/main`) | Revised Status |
|---|---|---|---|---|
| **M-01 / SA-01** | P0 / High | Unauthenticated workspace boundary & broken tenant isolation | `apps/backend/app/api/v1/endpoints/auth.py`, `organizations.py`, `workspaces.py`; Alembic `f78691db4e0b_initial_schema_and_rls.py` & `f7640d310a1c_auth_rbac_invitations_and_sharing.py`; `test_tenant_isolation_rls.py` | **Resolved** (verified in source; runtime verification via CI Stage 5) |
| **M-02 / SA-03, SA-04** | P1 / High | Secret handling, fixed webhook default, `DATABASE_URL` logged at startup | `apps/backend/app/main.py` logs structured `application_startup` without `DATABASE_URL`; `SecretStr` used in `apps/backend/app/core/config.py`; `JWT_SECRET_KEY` still has a dev default string (`change-me-in-env-...`) | **Partially addressed** (DSN logging fixed; dev secret defaults remain in `config.py` — requires production env guard verification) |
| **M-03 / SA-02** | P1 / High | Approval integrity (approval saved before resume, rejection treated as approved) | Replaced by `apps/backend/app/workflows/` + `apps/backend/app/registration/` + `AsyncPostgresSaver` | **Requires runtime verification** |
| **M-04** | P1 / High | Intake and export contract mismatch | Replaced by Next.js 15 frontend (`apps/frontend/`) + typed Pydantic schemas (`apps/backend/app/schemas/`) | **Obsolete due to architectural replacement** |
| **M-05** | P1 / High | In-memory state (`PostgresBusinessProfileRepository` dicts & `MemorySaver`) | SQLAlchemy 2.0 + Alembic (9 migrations) + `AsyncPostgresSaver` in `apps/backend/app/main.py` | **Resolved** |
| **M-06 / SA-10** | P1 / High | Dependency & build provenance (no lockfile, vulnerable Vite/esbuild, Node 20) | `uv sync --locked` in `.github/workflows/ci.yml`; Next.js 15.3.3 replaces Vite 5.4.21; `npm ci` used in CI | **Resolved** (Node 20 still used in CI) |
| **M-07** | P1 / High | Truthful execution & observability (silent hardcoded fallback, liveness-only health) | `apps/backend/app/observability/middleware.py`, `mask_telemetry_payload`, 56-scenario evals | **Requires runtime verification** |
| **M-08** | P1 / High | End-to-end acceptance evidence | 8-stage CI pipeline with unit, integration, RLS, security, adversarial, and 56-case evals | **Resolved** (in CI definition; local execution not run) |
| **SA-05** | High | Sensitive data & exception disclosure in API streams | `handle_domain_error` in `apps/backend/app/main.py` uses `mask_telemetry_payload()` on error message & details | **Resolved** |
| **SA-P03** | Medium | DOM XSS through `innerHTML` error rendering in `frontend/src/main.js` | Legacy `frontend/` deleted; replaced by React 19 / Next.js 15 (`apps/frontend/`) | **Obsolete due to architectural replacement** |
| **SA-P05** | Medium | Credentialed CORS with dev origins | `apps/backend/app/main.py` still uses `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]` | **Still present** |
