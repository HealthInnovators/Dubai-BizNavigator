# Backend Remediation Backlog

| ID | Priority | Component & File | Issue | Proposed Remediation |
|---|---|---|---|---|
| **REM-01** | **P0** | `apps/backend/app/core/config.py` | Default `JWT_SECRET_KEY` & DB credentials without prod startup guard | Enforce non-default secrets when `ENVIRONMENT in (STAGING, PRODUCTION)` |
| **REM-02** | **P0** | `apps/backend/app/main.py` | Broad CORS (`allow_methods=["*"]`, `allow_headers=["*"]`) | Restrict to explicit method and header allowlists |
| **REM-03** | **P1** | `apps/backend/app/workflows/engine.py` | Process-local `self._jobs` and `self._tasks` | Persist workflow job state in PostgreSQL/Redis |
| **REM-04** | **P1** | `apps/backend/app/integrations/email.py` | Logging-only auth email adapter | Integrate SMTP/transactional email provider |
| **REM-05** | **P1** | `apps/backend/evals/run_langfuse_evals.py` | `--dry-run` exited with code `1` | Diagnose and fix dry-run failure / quality-gate threshold |
| **REM-06** | **P2** | `apps/backend/tests/unit/` | 7/13 unit test files exceed 45s on 8 GB RAM | Profile heavy module imports & optimize test fixtures |
