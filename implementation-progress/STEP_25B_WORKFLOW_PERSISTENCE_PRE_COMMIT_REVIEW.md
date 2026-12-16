# Step 25B workflow persistence independent pre-commit review

Verdict: WORKFLOW PERSISTENCE PARTIALLY COMPLETE

## Reviewed scope and results

Reviewed every changed backend file, migration, test, frontend hook/call site/types and new documentation. Application composition always uses persistence; failures cannot silently switch production job metadata/history to local state. Explicit local tests remain separate. Workspace and authenticated actor flow is preserved through endpoints; artifact-only grants cannot read full state; tenant predicates and journal composite FK supplement RLS. Legacy SDK-native checkpoint RLS remains unimplemented/unverified, as documented, rather than being described as solved.

Job creation precedes task scheduling only after commit. All repository mutations flush before transaction-local tenant binding clears. Job-row locks serialize owner/transition/sequence writes; status and event share the same transaction. Terminal guards and owner/lease checks prevent stale metadata writers. SQL/graph commits are separate and may diverge after failure; no atomicity or safe automatic takeover is claimed. Queue dispatch after submit-process loss is not implemented. These are explicit remaining recovery gaps, not hidden success guarantees.

Reviewed graph generator drain before indexing interrupts, current checkpoint/gate match, explicit human approval and rejection preservation. Setup completion now requires both COMPLETED graph phase and checkpoint identity; diagnostic completion does not query irrelevant graph state. Foreground execution errors propagate safely; background failures retain generic status diagnostics. Running cancellation remains pending until valid owner acknowledgement; metadata-only queued/awaiting cancellation works without local handles/graph connection. Already-started external effects cannot be rolled back by task cancellation.

Replay/live use one durable ordered source, bounded pages/connections, tenant/job cursors and client duplicate handling. Terminal event is committed with its status before exposure. Read status before event query prevents a just-committed terminal status from hiding the final event. Connections close at awaiting gates/terminal exhaustion or explicit resource bounds; caller restart is required for continued delivery. No destructive retention policy or new broker was added. Frontend supplies real gate IDs and workspace IDs; actual-hook mock-boundary tests supplement existing source-contract checks. Full TypeScript/browser checks remain unavailable.

The independent continuation review reproduced and fixed the final-checkpoint/uppercase-phase defects plus stale frontend errors. Meaningful assertions were added, never removed to obtain passes. Static checks were not disabled. Existing CORS/settings and prior diagnostic/security code remain preserved. No unapproved dependencies, manifests/locks, external SDK packages or unrelated business functionality were changed.

## Remaining release/recovery blockers

Live migration/RLS/transaction/concurrency/worker restart tests are required before operational acceptance. Automatic queued/crashed execution recovery and native checkpoint-table tenant enforcement need explicit design/implementation review; metadata leases alone cannot solve them. Browser reconnection/type validation/performance and a retention policy need validation. The batch may be reviewed as a partial safe implementation; it does not fully close REM-03/REM-10 or establish production readiness.

Final distinct backend count: **288 passed** across 17 files: the previously selected 218 cases were newly executed in this batch, plus 70 workflow cases. These are not added to historical passes. Repeated development/continuation runs count once, using each file's last full execution. Node contributes 7 separate passing cases (3 existing source-contract checks and 4 actual-hook tests with mocked React/schema/HTTP boundaries); combined completed cases across frameworks: 295. Final failures/skips/errors/timeouts are zero; all final commands exit 0. Backend final-file launcher durations total 83.172 seconds. Recovery reran only the changing workflow file, not the successful 218-case inventory.

No PostgreSQL server was started or contacted. No migration was applied. Actual transactions, RLS enforcement, PostgreSQL row-lock contention, multi-worker delivery, process-kill/restart recovery, browser reconnection, frontend type checking and performance/RPO/RTO targets remain unverified. SQLite was not substituted. Automatic dispatch of queued jobs after process death and automatic stale-running recovery are NOT implemented; inputs are not duplicated into job metadata, so queued dispatch requires an approved checkpoint/intake strategy. Expired owners are never automatically replaced. A live graph writer or external side effect cannot be fenced merely by a metadata lease. Native SDK checkpoint-table RLS and its connection-context requirements remain a relevant REM-10 design/verification limitation; this batch enforces application tenant/workspace/thread ownership without claiming database-native checkpoint isolation. Graph checkpoints and SQLAlchemy job/event transactions are not atomic together: failure between them requires operator reconciliation, not blind replay. No exactly-once execution or SSE guarantee is claimed. Existing historical Langfuse failure/timeout causes and live model/Langfuse/Mem0 verification limitations remain unchanged. Production readiness is not claimed.

## Cleanup, confidentiality and proposed inventory

Final cleanup/scan/Git results and exact inventory are appended after task artifact removal. Proposed subject for later approval: `fix(workflows): persist jobs and resumable event history`. No staging or commit is authorized.

Final cleanup completed: removed .tmp_workflow_runner.py, apps/backend/.tmp_workflow_entry.py, .tmp_workflow_reports.py, apps/backend/.tmp_workflow_cases (125 enumerated children) and apps/backend/.tmp_workflow_cache (7 children). Validated resolved workspace paths and task-contained symlink targets; removed links/children individually without broad recursive deletion. Existing caches, virtualenv and user data preserved. No task Python/uv/pytest processes were found; none terminated.

Final raw/decoded-JSON confidentiality review across all intended files found no personal paths or actual credential signatures. Context candidates were synthetic tests or source/config references. All tracked and untracked files were checked for trailing whitespace; no findings. Both execution archives remain parseable and historical archives unchanged. Final all-14-file Ruff formatting check exits 0; exact paths are the original full-format command plus final engine/test refreshes, with final result appended to evidence.

Exact proposed inventory: 33 paths; 18 tracked modifications and 15 untracked additions.

- A `apps/backend/alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py`
- M `apps/backend/app/agents/orchestrator.py`
- M `apps/backend/app/api/deps.py`
- M `apps/backend/app/api/v1/endpoints/stream.py`
- M `apps/backend/app/api/v1/endpoints/workflows.py`
- M `apps/backend/app/database/rls.py`
- M `apps/backend/app/main.py`
- M `apps/backend/app/models/__init__.py`
- M `apps/backend/app/models/workflow_job.py`
- A `apps/backend/app/repositories/workflow_repo.py`
- M `apps/backend/app/services/execution_service.py`
- M `apps/backend/app/workflows/engine.py`
- M `apps/backend/app/workflows/events.py`
- A `apps/backend/tests/unit/test_workflow_persistence.py`
- M `apps/frontend/app/agent-workspace/page.tsx`
- M `apps/frontend/features/workflow/components/FoundationConsole.tsx`
- M `apps/frontend/hooks/useSseStream.ts`
- M `apps/frontend/services/apiClient.ts`
- A `apps/frontend/tests/workflow-stream.test.mjs`
- M `apps/frontend/types/platform.ts`
- M `implementation-progress/EXECUTION_STATE.md`
- M `implementation-progress/OPEN_ISSUE_REGISTER.md`
- A `implementation-progress/STEP_21_WORKFLOW_ARCHITECTURE_AND_PERSISTENCE_ANALYSIS.md`
- A `implementation-progress/STEP_22_DURABLE_WORKFLOW_JOB_PERSISTENCE.md`
- A `implementation-progress/STEP_23_WORKFLOW_LIFECYCLE_AND_RECOVERY.md`
- A `implementation-progress/STEP_24_DURABLE_SSE_EVENT_HISTORY_AND_RECONNECTION.md`
- A `implementation-progress/STEP_25_WORKFLOW_PERSISTENCE_REGRESSION.md`
- A `implementation-progress/STEP_25B_WORKFLOW_PERSISTENCE_PRE_COMMIT_REVIEW.md`
- A `implementation-progress/WORKFLOW_PERSISTENCE_ARCHITECTURE.md`
- A `implementation-progress/WORKFLOW_PERSISTENCE_CHANGELOG.md`
- A `implementation-progress/WORKFLOW_PERSISTENCE_EXECUTION_EVIDENCE.jsonl`
- A `implementation-progress/WORKFLOW_PERSISTENCE_EXECUTIVE_SUMMARY.md`
- A `implementation-progress/WORKFLOW_PERSISTENCE_REGRESSION_RESULTS.md`

Final Git: dev at fe5f271c84e403bcc5fc4bc84249f4f08a248a92; main 184a9c620d86e4728a06d1975aa96d6a49e4db68; empty index; no stage/commit/push/branch operation/deployment. No dependency manifests/locks or unrelated sources changed. Stop for explicit review of the partial implementation; Steps 26-30 remain unauthorized.
