# Prioritized Requirements Backlog

## P0 — Critical Security or Business Blockers

| ID | Issue & Evidence | Affected Files | Proposed Modification | Required Verification |
|---|---|---|---|---|
| **P0-01** | Default dev secrets (`JWT_SECRET_KEY`, `<REDACTED_DATABASE_CREDENTIAL>`) in `config.py` without production startup guard | `apps/backend/app/core/config.py` | Fail fast at startup if `ENVIRONMENT in (STAGING, PRODUCTION)` and default secrets are used. | Unit test for `Settings` validation |
| **P0-02** | Permissive CORS (`allow_methods=["*"]`, `allow_headers=["*"]`) with `allow_credentials=True` | `apps/backend/app/main.py` | Restrict `allow_methods` and `allow_headers` to explicit allowlists. | Integration test on CORS preflight |

## P1 — Mandatory Prototype Functionality

| ID | Issue & Evidence | Affected Files | Proposed Modification | Required Verification |
|---|---|---|---|---|
| **P1-01** | Process-local `self._jobs` and `self._tasks` in `AgentExecutionEngine` | `apps/backend/app/workflows/engine.py` | Persist job state in PostgreSQL/Redis for multi-worker/restart resilience. | Integration test across worker restart |
| **P1-02** | Logging-only auth email adapter | `apps/backend/app/integrations/email.py` | Wire SMTP / transactional email provider for verification & password reset. | Mock + staging email delivery test |

## P2 — Production Hardening and Reliability

| ID | Issue & Evidence | Affected Files | Proposed Modification | Required Verification |
|---|---|---|---|---|
| **P2-01** | SRD §6.1 (`INT-01`–`INT-04`) documents `/v1/sessions/*` instead of `/api/v1/workflows` | `docs/Dubai BizNavigator — System Requirements Document (SRD).docx` | Update SRD §6.1 to match `api/v1/router.py` (with stakeholder sign-off). | Documentation review |
| **P2-02** | Missing browser E2E tests for Next.js frontend & marketing site | `apps/frontend/`, `apps/marketing/` | Add Playwright E2E suite covering intake → HITL → artifact download. | CI browser job |

## P3 — Optional Improvements and Maintainability

| ID | Issue & Evidence | Affected Files | Proposed Modification | Required Verification |
|---|---|---|---|---|
| **P3-01** | `Makefile` lacks `marketing` dev/lint/test targets | `Makefile` | Add `marketing`, `marketing-lint`, `marketing-test` targets. | Local `make` check |
