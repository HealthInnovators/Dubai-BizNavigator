# Step 25 workflow persistence regression and interrupted-state recovery

## Step 25A recovery

Recovered dev fe5f271c84e403bcc5fc4bc84249f4f08a248a92, main 184a9c620d86e4728a06d1975aa96d6a49e4db68, empty index and authorized uncommitted changes. Initial recovery found only Step 21 analysis plus the execution journal; Steps 22-25 aggregates were unfinished. Task-owned runner/bootstrap were inspected before cleanup. No Python/uv/pytest processes were present. No successful 218-case inventory was repeated during continuation. Saved latest workflow count was already 61, superseding historical 58/59 reports; explicitly reran latest file before claims.

Reviewed latest foundation/setup parametrization, cancellation acknowledgement messages, conditional final checkpoint association and persistence ordering. Six reproduced completion/uppercase-phase defects were corrected within scope; metadata cancellation and diagnostic readiness were narrowed to the proper boundaries. Actual-hook Node tests reproduced/corrected stale error ownership. Full latest workflow runs supersede selected-case repro results without double-counting.

Final distinct backend count: **288 passed** across 17 files: the previously selected 218 cases were newly executed in this batch, plus 70 workflow cases. These are not added to historical passes. Repeated development/continuation runs count once, using each file's last full execution. Node contributes 7 separate passing cases (3 existing source-contract checks and 4 actual-hook tests with mocked React/schema/HTTP boundaries); combined completed cases across frameworks: 295. Final failures/skips/errors/timeouts are zero; all final commands exit 0. Backend final-file launcher durations total 83.172 seconds. Recovery reran only the changing workflow file, not the successful 218-case inventory.

| Suite | Collected | Passed | Failed | Skipped | Errors | Timeouts | Exit | Launcher seconds | Evidence record |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| tests/unit/test_workflow_persistence.py | 70 | 70 | 0 | 0 | 0 | 0 | 0 | 10.625 | 69 |
| tests/unit/test_langfuse_sync_security.py | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 5.016 | 16 |
| tests/unit/test_evaluation_runtime.py | 25 | 25 | 0 | 0 | 0 | 0 | 0 | 5.547 | 17 |
| tests/unit/test_observability_runtime.py | 11 | 11 | 0 | 0 | 0 | 0 | 0 | 4.625 | 18 |
| tests/unit/test_observability.py | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 4.922 | 19 |
| tests/integration/test_langfuse_evaluation_50_plus.py | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 8.313 | 20 |
| tests/unit/test_mem0_initialization.py | 10 | 10 | 0 | 0 | 0 | 0 | 0 | 1.703 | 21 |
| tests/unit/test_mem0_privacy_and_tools.py | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 3.859 | 22 |
| tests/unit/test_agents_individual.py | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 3.969 | 23 |
| tests/unit/test_corporate_banking_engine.py | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0.937 | 24 |
| tests/unit/test_execution_engine.py | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 5.343 | 25 |
| tests/unit/test_integration_framework.py | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 4.016 | 26 |
| tests/unit/test_multi_agent_architecture.py | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 5.625 | 27 |
| tests/unit/test_regulatory_research_and_citations.py | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 3.531 | 28 |
| tests/unit/test_config.py | 27 | 27 | 0 | 0 | 0 | 0 | 0 | 1.515 | 29 |
| tests/unit/test_cors.py | 18 | 18 | 0 | 0 | 0 | 0 | 0 | 7.11 | 30 |
| tests/unit/test_config_security_regressions.py | 86 | 86 | 0 | 0 | 0 | 0 | 0 | 6.516 | 31 |
| frontend-tests (Node) | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0.203 | 60 |
| frontend-workflow-tests (Node) | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 0.235 | 59 |

- Full syntax: exit 0, 0.235 s, evidence record 61; `-m py_compile app/agents/orchestrator.py app/api/deps.py app/api/v1/endpoints/stream.py app/api/v1/endpoints/workflows.py app/database/rls.py app/main.py app/models/__init__.py app/models/workflow_job.py app/repositories/workflow_repo.py app/services/execution_service.py app/workflows/engine.py app/workflows/events.py tests/unit/test_workflow_persistence.py alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py`.
- Full Ruff lint: exit 0, 0.218 s, evidence record 62; `-m ruff check app/agents/orchestrator.py app/api/deps.py app/api/v1/endpoints/stream.py app/api/v1/endpoints/workflows.py app/database/rls.py app/main.py app/models/__init__.py app/models/workflow_job.py app/repositories/workflow_repo.py app/services/execution_service.py app/workflows/engine.py app/workflows/events.py tests/unit/test_workflow_persistence.py alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py`.
- Full Ruff format verification: exit 0, 0.141 s, evidence record 63; `-m ruff format --check app/agents/orchestrator.py app/api/deps.py app/api/v1/endpoints/stream.py app/api/v1/endpoints/workflows.py app/database/rls.py app/main.py app/models/__init__.py app/models/workflow_job.py app/repositories/workflow_repo.py app/services/execution_service.py app/workflows/engine.py app/workflows/events.py tests/unit/test_workflow_persistence.py alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py`.
- Scoped mypy: exit 0, 13.828 s, evidence record 64; `-m mypy app/repositories/workflow_repo.py app/models/workflow_job.py app/workflows/engine.py app/workflows/events.py app/services/execution_service.py app/api/deps.py app/api/v1/endpoints/workflows.py app/api/v1/endpoints/stream.py app/agents/orchestrator.py app/main.py app/database/rls.py`.
- Full application mypy: exit 0, 2.703 s, evidence record 71; `-m mypy app`.

See WORKFLOW_PERSISTENCE_REGRESSION_RESULTS.md for detailed methods, intermediate failures, frontend limitations and command records. Independent review and exact proposed inventory are in STEP_25B_WORKFLOW_PERSISTENCE_PRE_COMMIT_REVIEW.md. No actual migrations, services, staging, commit or push occurred.

No PostgreSQL server was started or contacted. No migration was applied. Actual transactions, RLS enforcement, PostgreSQL row-lock contention, multi-worker delivery, process-kill/restart recovery, browser reconnection, frontend type checking and performance/RPO/RTO targets remain unverified. SQLite was not substituted. Automatic dispatch of queued jobs after process death and automatic stale-running recovery are NOT implemented; inputs are not duplicated into job metadata, so queued dispatch requires an approved checkpoint/intake strategy. Expired owners are never automatically replaced. A live graph writer or external side effect cannot be fenced merely by a metadata lease. Native SDK checkpoint-table RLS and its connection-context requirements remain a relevant REM-10 design/verification limitation; this batch enforces application tenant/workspace/thread ownership without claiming database-native checkpoint isolation. Graph checkpoints and SQLAlchemy job/event transactions are not atomic together: failure between them requires operator reconciliation, not blind replay. No exactly-once execution or SSE guarantee is claimed. Existing historical Langfuse failure/timeout causes and live model/Langfuse/Mem0 verification limitations remain unchanged. Production readiness is not claimed.
