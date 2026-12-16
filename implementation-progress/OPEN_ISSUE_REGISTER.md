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

## Steps 17-18 current runtime disposition
Historical REM-05 exit1 is NOT REPRODUCED; original traceback/cause remain unavailable. Current dry-run completes56 cases with explicit sample labels, unchanged thresholds and zero outbound attempts. Offline isolation/dataset/scoring and directlyaffected observability lifecycle/trace-ID defects are RESOLVED AND VERIFIED in targeted tests; final batchstaticverification pending. No live modelquality or Langfuse delivery claim. Sandbox pytesttemporary-directory errors were execution-environment issues and are retained in Step18, not counted as functional passes. Other historical/deferred issues unchanged.

## Step19 current Mem0 disposition
Historical default-home import failure: ENVIRONMENT LIMITATION / sandboxrestriction; controlledhomeguard reproduces the import-time directory requirement without writinghome. InstalledSDK2.2.1 imports successfully with supportedwritableMEM0_DIR and zero outboundattempts. Verifiedapplicationinitializationgaps (missingstatepath integration, platformcredentialabsence switchingtoOSS) fixed withoutchangingvectorbackend or PostgreSQLfallback. New10-caseinitialization suite passes; finalbatchstatic/runtimeverificationpending. RealPgVector/embedding/platform/persistentretrievalremainunverified. Nohomepermissionschanged or paidcalls.


## Step 20A-20B recovered final disposition

REM-05: historical failure NOT REPRODUCED; offline defects fixed and verified; live delivery/model quality pending. REM-06: historical cause unconfirmed, seven files/28 cases now pass offline. REM-07: home-write environment limitation; supported state directory and provider-preserving initialization verified; live persistent backend pending. Final distinct result 211 passes with successful static checks. New review blocker AI-RUNTIME-REVIEW-01: raw SDK exception logging in runner dataset-sync paths, as detailed in STEP_20B_AI_RUNTIME_PRE_COMMIT_REVIEW.md. Previously committed security code remains unchanged. Other deferred issues remain deferred.


## Steps 20C-20D final outcome

AI-RUNTIME-REVIEW-01 RESOLVED AND VERIFIED: both synchronization diagnostics now log only exception class plus operation/failure event. Original synthetic reproduction retained (4 expected failures/3 passes); final fresh distinct regression 218 passed (131 prior security + 80 prior runtime/evaluation/memory + 7 new sync security), zero final failures/skips/errors/timeouts. Syntax/Ruff/scoped and full mypy passed, full scope 152 application files. Corrected 56-case sample dry run passes all gates with zero attempts and unchanged thresholds. Intermediate blocked EC2 metadata discovery is retained separately, corrected only in the diagnostic environment. See STEP_20C_LANGFUSE_DIAGNOSTIC_SECURITY_FIX.md, STEP_20D_AI_RUNTIME_FINAL_REGRESSION.md and separate new JSONL evidence. READY WITH VERIFICATION LIMITATIONS. Historical Langfuse exit-1 cause remains unknown; historical timeout cause remains unconfirmed. Live model quality, actual Langfuse delivery, persistent Mem0 backend behavior and full backend integration remain unverified. No staging, commits, pushes or Steps 21-25.
