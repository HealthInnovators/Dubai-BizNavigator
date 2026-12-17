# Workflow recovery regression evidence

Source: WORKFLOW_RECOVERY_EXECUTION_EVIDENCE.jsonl, 47 parseable records (46 child command records and one final context/fingerprint record). Earlier committed WORKFLOW_PERSISTENCE_EXECUTION_EVIDENCE.jsonl remains unchanged with 72 records. The final context retains the offline bootstrap/launcher sources and 13 source fingerprints; temporary runner files are not proposed commit files.

The interrupted reported inventory is confirmed: 342 backend cases (54 recovery + 70 persistence + 218 others), plus 27 frontend, equals 369. Final review added five backend drained-stream cases and two frontend replay cases. Final distinct completed inventory is **347 backend + 29 frontend = 376**, not a sum of repeated runs. Backend node IDs include parametrized cases (including whitespace-containing parameter IDs); collected counts, all-pass summaries and exit codes were reconciled across 18 files. The last full execution per file is selected. One Python test identifier was subsequently renamed for clarity; assertions and application behavior were unchanged.

Only recovery (59), persistence (70) and frontend (29) were rerun during 25H.1: 158 newly executed final cases. The 218 other passes are preserved from the interrupted batch; their directly exercised implementation did not change during the SSE correction. They are not 218 fresh 25H.1 executions or a complete backend suite. Existing 70 tests include migration offline SQL/ancestry tests; no PostgreSQL server was used.

| Suite (backend paths relative to apps/backend) | Collected | Passed | Failed | Skipped | Errors | Timeouts | Exit | Launcher seconds | Evidence boundary |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `tests/unit/test_workflow_recovery.py` | 59 | 59 | 0 | 0 | 0 | 0 | 0 | 13.516 | 25H.1 rerun |
| `tests/unit/test_workflow_persistence.py` | 70 | 70 | 0 | 0 | 0 | 0 | 0 | 33.844 | 25H.1 rerun |
| `tests/unit/test_langfuse_sync_security.py` | 7 | 7 | 0 | 0 | 0 | 0 | 0 | 6.421 | Preserved interrupted-batch run |
| `tests/unit/test_evaluation_runtime.py` | 25 | 25 | 0 | 0 | 0 | 0 | 0 | 7.297 | Preserved interrupted-batch run |
| `tests/unit/test_observability_runtime.py` | 11 | 11 | 0 | 0 | 0 | 0 | 0 | 4.860 | Preserved interrupted-batch run |
| `tests/unit/test_observability.py` | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 4.641 | Preserved interrupted-batch run |
| `tests/integration/test_langfuse_evaluation_50_plus.py` | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 8.437 | Preserved interrupted-batch run |
| `tests/unit/test_mem0_initialization.py` | 10 | 10 | 0 | 0 | 0 | 0 | 0 | 1.719 | Preserved interrupted-batch run |
| `tests/unit/test_mem0_privacy_and_tools.py` | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 3.454 | Preserved interrupted-batch run |
| `tests/unit/test_agents_individual.py` | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 3.562 | Preserved interrupted-batch run |
| `tests/unit/test_corporate_banking_engine.py` | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0.906 | Preserved interrupted-batch run |
| `tests/unit/test_execution_engine.py` | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 5.094 | Preserved interrupted-batch run |
| `tests/unit/test_integration_framework.py` | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 4.031 | Preserved interrupted-batch run |
| `tests/unit/test_multi_agent_architecture.py` | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 5.453 | Preserved interrupted-batch run |
| `tests/unit/test_regulatory_research_and_citations.py` | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 3.688 | Preserved interrupted-batch run |
| `tests/unit/test_config.py` | 27 | 27 | 0 | 0 | 0 | 0 | 0 | 1.532 | Preserved interrupted-batch run |
| `tests/unit/test_cors.py` | 18 | 18 | 0 | 0 | 0 | 0 | 0 | 6.125 | Preserved interrupted-batch run |
| `tests/unit/test_config_security_regressions.py` | 86 | 86 | 0 | 0 | 0 | 0 | 0 | 8.313 | Preserved interrupted-batch run |
| Node: frontend.test.mjs + workflow-stream.test.mjs | 29 | 29 | 0 | 0 | 0 | 0 | 0 | 0.312 | 25H.1 rerun |

Final selected backend launcher durations total 122.893 seconds; final frontend launcher 0.312 seconds. Launcher durations include process startup and differ from pytest/Node internal durations, both preserved in raw outputs. All selected final runs have zero failures, skips, errors and timeouts. Every selected pytest output reports OFFLINE_GUARD outbound_attempts=0. The socket guard is installed before imports, blocks DNS/connect/sendto and permits only the event loop's thread-local socketpair operation. Keys/telemetry/discovery were disabled in the child environment and restored by child process termination. No global production monkeypatch exists.

## Intermediate failures retained

Initial Ruff lint exit 1 was corrected without suppressions. REC-02 red test run collected 28 frontend cases, passed 27 and failed 1, exit 1 in 0.562 launcher seconds. Its corrected final suite passes 29; the red result is not counted as a final pass. No meaningful assertion was removed. Earlier 48/54 recovery and 27 frontend runs are not added to final counts.

## Final static verification

Python syntax: 11 files, exit 0, 0.250 seconds. Ruff lint: 11 files, exit 0, 0.203 seconds. Ruff format check: 11 files, exit 0, 0.156 seconds. Scoped mypy: 10 application files, exit 0, 19.218 seconds. Full mypy: 154 application files, exit 0, 4.781 seconds. Existing unused mem0 mypy-section and dependency deprecation warnings are retained, not failures. Frontend installed tsc/ESLint binaries are absent; package scripts alone are not executable tooling. Node TS stripping is not type checking. Source-level inspection respected noUncheckedIndexedAccess and both consumer APIs. No dependency installation.

No new migration. Committed 7c20d2510001 ancestry/upgrade/downgrade SQL tests passed offline and its file is unchanged. No migration applied; live SQL/RLS/locking not verified. Final tracked and untracked whitespace/confidentiality checks are reported in STEP_25H_RECOVERY_REGRESSION_AND_REVIEW.md.

Company-setup queued redispatch lacks an approved immutable durable execution-input contract. Expired-owner takeover, crashed-worker execution recovery and automatic external-side-effect replay remain unsupported. Metadata leases fence job/event transactions, not native SDK checkpoint writes or in-flight external actions. Graph/job updates are separate transactions; graph/job reconciliation and persistent LangGraph restart recovery remain unverified. Native SDK checkpoint tables have no verified tenant RLS/transaction context. Live PostgreSQL transactions, locking, RLS, multi-worker execution, cross-process delivery and actual process restart were not tested. Browser behavior, executable TypeScript/ESLint checks, cursor storage across reload, retention policy and performance/RPO/RTO remain pending. No exactly-once or production-readiness claim. Historical Langfuse exit-1 and timeout causes remain unknown; live model quality, Langfuse delivery, persistent Mem0 behavior and full backend integration remain unverified.
