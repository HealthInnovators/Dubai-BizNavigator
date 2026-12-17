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
## Steps 21-25 current investigation

REM-03 and REM-08 reproduced in current source: API job registry and SSE history remain process-local. REM-10: saver exists but startup fallback, authorization linkage and safe recovery need work. Selected existing PostgreSQL/SQLAlchemy persistence; automatic stale-running takeover withheld because side-effect/checkpoint fencing is unproven. See Step 21 analysis. Implementation/verification in progress; no issue marked fully resolved.

## Steps 25A-25B final workflow disposition

| Finding | Disposition | Remaining work |
|---|---|---|
| REM-03 durable jobs | PARTIALLY RESOLVED | SQL metadata/lifecycle implemented and offline-tested; live persistence/concurrency and queued/crashed dispatch/recovery remain outstanding. |
| REM-08 durable SSE | IMPLEMENTED — LIVE VERIFICATION PENDING | Journal/replay/cursor/privacy/caller-reconnect implemented; real PostgreSQL/cross-process/browser/performance validation and retention policy pending. |
| REM-10 relevant checkpoint recovery | PARTIALLY RESOLVED | Checkpoint/gate identity and workspace guards implemented; native SDK RLS, process-kill recovery, graph/job reconciliation and side-effect fencing unresolved. |

Final distinct backend count: **288 passed** across 17 files: the previously selected 218 cases were newly executed in this batch, plus 70 workflow cases. These are not added to historical passes. Repeated development/continuation runs count once, using each file's last full execution. Node contributes 7 separate passing cases (3 existing source-contract checks and 4 actual-hook tests with mocked React/schema/HTTP boundaries); combined completed cases across frameworks: 295. Final failures/skips/errors/timeouts are zero; all final commands exit 0. Backend final-file launcher durations total 83.172 seconds. Recovery reran only the changing workflow file, not the successful 218-case inventory.

No PostgreSQL server was started or contacted. No migration was applied. Actual transactions, RLS enforcement, PostgreSQL row-lock contention, multi-worker delivery, process-kill/restart recovery, browser reconnection, frontend type checking and performance/RPO/RTO targets remain unverified. SQLite was not substituted. Automatic dispatch of queued jobs after process death and automatic stale-running recovery are NOT implemented; inputs are not duplicated into job metadata, so queued dispatch requires an approved checkpoint/intake strategy. Expired owners are never automatically replaced. A live graph writer or external side effect cannot be fenced merely by a metadata lease. Native SDK checkpoint-table RLS and its connection-context requirements remain a relevant REM-10 design/verification limitation; this batch enforces application tenant/workspace/thread ownership without claiming database-native checkpoint isolation. Graph checkpoints and SQLAlchemy job/event transactions are not atomic together: failure between them requires operator reconciliation, not blind replay. No exactly-once execution or SSE guarantee is claimed. Existing historical Langfuse failure/timeout causes and live model/Langfuse/Mem0 verification limitations remain unchanged. Production readiness is not claimed.


## Steps 25D?25H.1 current disposition

| Issue | Classification | Remaining work |
|---|---|---|
| REM-03 | PARTIALLY RESOLVED | Only first diagnostic execution dispatch supported; setup durable inputs, crashed workers and live distributed recovery pending. |
| REM-08 | IMPLEMENTED ? LIVE VERIFICATION PENDING | Journal/replay and bounded reconnect implemented; cross-process/browser behavior, retention and performance pending. |
| REM-10 | PARTIALLY RESOLVED | Checkpoint-bound approval claim and deployment fail-closed startup added; native SDK RLS, fencing and live persistent recovery unresolved. |
| REM-14 relevant tenant scope | PARTIALLY RESOLVED | Explicit tenant/RLS and current actor/workspace checks inspected and mocked; native checkpoint RLS and live enforcement unverified. Broader issue not closed. |
| REM-20 relevant recovery/performance scope | PARTIALLY RESOLVED | Safe diagnostic first-dispatch boundary established; crash recovery and measured recovery/performance targets unresolved. Broader issue not closed. |

REC-01 locked checkpoint-claim guard corrected and offline-tested. REC-02 historical HITL event truncated replay; reproduced with one expected failing Node case, corrected with drained-journal control, final 29 frontend and 59 recovery cases pass. Final distinct inventory 376; verification boundaries and review in STEP_25H_RECOVERY_REGRESSION_AND_REVIEW.md. No full recovery or production-readiness claim. All earlier unrelated/deferred issues remain unchanged.


## Steps26-30 final disposition

| Issue | Classification | Evidence boundary |
|---|---|---|
| REM-01 | RESOLVED AND VERIFIED within prior offline configuration boundary | Existing settings/JWT deployment hardening retained; no full infrastructure claim. |
| REM-02 | RESOLVED AND VERIFIED within prior offline CORS boundary | Existing allowlists retained; 18 CORS cases pass. |
| REM-04 | IMPLEMENTED — LIVE VERIFICATION PENDING | Secure configurable SMTP and explicit deployment unavailability; no real delivery. |
| REM-12 | DEFERRED | Field encryption/key custody/backfill not implemented here. |
| REM-14 | PARTIALLY RESOLVED | Scoped identity/resource corrections tested offline; live RLS and SDK isolation pending. |
| REM-18 | ENVIRONMENT LIMITATION | Node/source checks completed; browser/TypeScript/ESLint execution pending. |
| REM-03 / REM-10 | PARTIALLY RESOLVED | Prior workflow recovery limitations unchanged. |
| REM-08 | IMPLEMENTED — LIVE VERIFICATION PENDING | Prior SSE verification limitations unchanged. |
| Relevant REM-20 scope | PARTIALLY RESOLVED | Recovery/performance unmeasured; broader issue remains open. |

AUTH-01..08, EMAIL-01/02 and TENANT-01..03 corrected within offline boundaries.398 selected backend+32 frontend=430; historical347/29 and SMTP22 not added. Full mypy156 passes. No real delivery/IdP/Redis/PostgreSQL proof. Step30 records exact boundaries/risks. Earlier unrelated/deferred issues preserved.
