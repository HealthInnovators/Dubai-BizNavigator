# Consolidated issue register

## Current Step 16B-16C disposition - 2026-12-15

| Finding | Current evidence and limit | Status |
|---|---|---|
| REM-01A | Settings field/source/model errors rebuilt without rejected inputs or raw chains; errors/json/traceback/logs verified at direct/factory/model validation and startup boundaries. Raw third-party APIs/frame-local collectors remain outside the guarantee. | RESOLVED AND VERIFIED |
| REM-01B | Runtime and migration settings share SQLAlchemy URL/dialect plus libpq validation; 36 new database cases pass offline. Actual login/passfile/privileges/migrations remain live checks. | RESOLVED AND VERIFIED |
| REM-01C | PyJWT key preparation rejects incompatible PEM/SSH for all three allowed HMAC modes; length, token roundtrip and bad-signature tests pass. Key entropy/rotation/custody require operations evidence. | RESOLVED AND VERIFIED |

Current final run: 131 distinct targeted passes, no final failures/skips/errors/timeouts; syntax/Ruff/scoped and full mypy pass. No newly established material defect within the approved boundaries. Verdict: READY WITH VERIFICATION LIMITATIONS. All deferred/blocked historical issues below remain unchanged; no full-suite or live-infrastructure claim is made. [Step 16C](STEP_16C_FINAL_SECURITY_REGRESSION.md) records current evidence and proposed inventories.

## Historical consolidated register

The original Step 16 disposition below is historical; Step 16A blocked REM-01 until the current corrections above. Historical test timeout causes remain unconfirmed.

| Source | Finding and remaining evidence | Disposition |
|---|---|---|
| REM-01 / P0-01 / part of M-02 | Development credentials accepted at deployment startup | Step 13 |
| REM-02 / P0-02 / SA-P05 | Broad credentialed browser policy | Step 14 |
| REM-17 / Step 01 | Secret and coverage ignore gaps | Step 15 |
| REM-03 / P1-01 / M-05 | Process-local jobs and tasks need restart and multi-worker verification | DEFERRED |
| REM-04 / P1-02 | Logging-only account email requires delivery verification | DEFERRED |
| REM-05 / M-07 | Evaluation dry run exited 1, traceback unavailable | DEFERRED |
| REM-06 / Step 09 | Seven file timeouts and an earlier agent-test exit 1 lack conclusive diagnostics | DEFERRED |
| Step 05 | Mem0 home write denied during sandbox import | BLOCKED |
| M-01, M-03, M-04, M-05 | Tenant isolation, HITL integrity, intake/export contract and durable checkpoints need integration evidence | DEFERRED |
| M-02, M-06 | Broader disclosure/build-layer risk, shipped dependency and license provenance need release evidence | DEFERRED |
| M-07, M-08 | Truthful stream termination, live observability, deployment smoke, browser acceptance and performance | DEFERRED |
| P2-01, P2-02, P3-01 | SRD endpoint reconciliation, browser E2E and marketing Make targets | DEFERRED |
| Coverage matrix | Banking mTLS, regulatory/LLM accuracy, monitor soak and RLS remain unverified | DEFERRED |

The original master audit and its subordinate findings remain preserved in [the historical register](../audit-reports/MASTER_AUDIT_REPORT.md). Its priorities concern an earlier tree. [Post-merge dispositions](../post-merge-verification/HISTORICAL_AUDIT_STATUS.md) and the [baseline backlog](BACKEND_REMEDIATION_BACKLOG.md) retain their original evidence.

Batch disposition: REM-01, REM-02 and REM-17 are RESOLVED AND VERIFIED within the offline scope in Step 16. Historical M-09 (optional feature claims), M-10 (workflow ports and legacy clients), M-11 (performance and telemetry review) and M-12 (naming and obsolete helper cleanup) remain DEFERRED pending current-tree review.
