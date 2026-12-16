# Workflow persistence regression results

Evidence: WORKFLOW_PERSISTENCE_EXECUTION_EVIDENCE.jsonl contains exact args, sanitized stdout/stderr, exit and launcher seconds. All verification is sequential using existing backend CPython 3.12.12 and installed dependencies, with 120-second per-file budgets; the recovered runtime inventory remained under the 15-minute aggregate budget. No full backend suite was run. Existing uv was located in its previously recorded tools path read-only; Python environment used directly, without sync/install.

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

## Static and migration results

- Full syntax: exit 0, 0.235 s, evidence record 61; `-m py_compile app/agents/orchestrator.py app/api/deps.py app/api/v1/endpoints/stream.py app/api/v1/endpoints/workflows.py app/database/rls.py app/main.py app/models/__init__.py app/models/workflow_job.py app/repositories/workflow_repo.py app/services/execution_service.py app/workflows/engine.py app/workflows/events.py tests/unit/test_workflow_persistence.py alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py`.
- Full Ruff lint: exit 0, 0.218 s, evidence record 62; `-m ruff check app/agents/orchestrator.py app/api/deps.py app/api/v1/endpoints/stream.py app/api/v1/endpoints/workflows.py app/database/rls.py app/main.py app/models/__init__.py app/models/workflow_job.py app/repositories/workflow_repo.py app/services/execution_service.py app/workflows/engine.py app/workflows/events.py tests/unit/test_workflow_persistence.py alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py`.
- Full Ruff format verification: exit 0, 0.141 s, evidence record 63; `-m ruff format --check app/agents/orchestrator.py app/api/deps.py app/api/v1/endpoints/stream.py app/api/v1/endpoints/workflows.py app/database/rls.py app/main.py app/models/__init__.py app/models/workflow_job.py app/repositories/workflow_repo.py app/services/execution_service.py app/workflows/engine.py app/workflows/events.py tests/unit/test_workflow_persistence.py alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py`.
- Scoped mypy: exit 0, 13.828 s, evidence record 64; `-m mypy app/repositories/workflow_repo.py app/models/workflow_job.py app/workflows/engine.py app/workflows/events.py app/services/execution_service.py app/api/deps.py app/api/v1/endpoints/workflows.py app/api/v1/endpoints/stream.py app/agents/orchestrator.py app/main.py app/database/rls.py`.
- Full application mypy: exit 0, 2.703 s, evidence record 71; `-m mypy app`.

Full mypy covers 153 application files. Final affected engine/tests received additional syntax/lint refreshes where needed; see command ledger. An existing unused mem0 mypy section and pytest-asyncio/Alembic deprecation warnings remain visible. Migration SQL generation exit 0 / 2.000 s is offline only; final workflow tests separately validate revision ancestry, upgrade/downgrade SQL, RLS clauses, constraints and preservation of old tables. No migration was applied. Frontend compiler/dependencies are unavailable locally, so TypeScript typecheck/lint and browser tests were not run; Node stripping/execution is not type checking.

## Preserved intermediate outcomes

Early Ruff checks found introduced formatting/unused-import issues; fixed without disabling checks. Initial scoped mypy found six introduced type issues; typed SQLAlchemy session, iterator/coroutine typing, method naming and variable corrections passed subsequent checks. Expanded 52-case run had one test-fixture NameError (missing asyncio import), corrected; 51 partial passes were not added. Earlier workflow runs 47/52/58/59/61 are historical development checkpoints, not additive. Step 25A reproduced six false-completion/uppercase-phase defects (6 failures/61 deselected, exit 1/6.984 s), corrected them and added missing-checkpoint and cancellation-readiness assertions. Frontend race reproduction had 3 passes/1 failure, exit 1/0.406 s; after a controller ownership guard all four actual-hook tests pass. Original frontend Node child passed 3/3, exit 0/0.375 s even though the temporary launcher's terminal print failed after saving evidence on a non-UTF console; terminal encoding was corrected without changing that child result. No timeout occurred. Failed development runs, deselections and repeat passes are excluded from final distinct totals.

Mocked persistence tests exercise actual repository SQL construction, lifecycle guards, explicit flush calls and a simulated rollback boundary. They do not prove PostgreSQL transactions, concurrency or RLS. A real installed LangGraph MemorySaver test preserves pending gate/checkpoint IDs across fresh orchestrator objects; this is in-process shared saver evidence, not durable database/process-restart evidence. No offline sample evaluation was represented as live model accuracy.

No PostgreSQL server was started or contacted. No migration was applied. Actual transactions, RLS enforcement, PostgreSQL row-lock contention, multi-worker delivery, process-kill/restart recovery, browser reconnection, frontend type checking and performance/RPO/RTO targets remain unverified. SQLite was not substituted. Automatic dispatch of queued jobs after process death and automatic stale-running recovery are NOT implemented; inputs are not duplicated into job metadata, so queued dispatch requires an approved checkpoint/intake strategy. Expired owners are never automatically replaced. A live graph writer or external side effect cannot be fenced merely by a metadata lease. Native SDK checkpoint-table RLS and its connection-context requirements remain a relevant REM-10 design/verification limitation; this batch enforces application tenant/workspace/thread ownership without claiming database-native checkpoint isolation. Graph checkpoints and SQLAlchemy job/event transactions are not atomic together: failure between them requires operator reconciliation, not blind replay. No exactly-once execution or SSE guarantee is claimed. Existing historical Langfuse failure/timeout causes and live model/Langfuse/Mem0 verification limitations remain unchanged. Production readiness is not claimed.
