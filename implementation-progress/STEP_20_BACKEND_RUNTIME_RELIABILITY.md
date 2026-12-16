# Step 20 - backend unit-test timeout investigation

Historical Step 09/11 report seven 45-second file timeouts and an earlier agent-test exit 1. No historical traceback, process samples, plugin inventory, per-case outcomes or phase timing establishes their cause. Prior assertions that heavy imports or 8 GB RAM caused the timeouts are unconfirmed. Historical evidence is preserved, not rewritten.

All seven named files still exist. Inspected pyproject/conftest/plugin configuration, test bodies, imports, fixture initialization, retries, async/background cleanup and dependencies. The selected files use deterministic application logic, MemorySaver/in-process events, fake Langfuse clients or HTTP MockTransport, without database lifespan/real storage fixtures. The integration framework test generates synthetic temporary mTLS material and uses zero retry backoff; it does not call a bank. Real database/RLS/memory lifecycle integration tests remain outside these offline runs. No meaningful assertion was removed or marked skipped.

## Controlled execution

One 120-second child process per file, sequential; plugin autoload disabled and pytest_asyncio.plugin explicitly enabled. Provider keys are cleared, environment=testing and external tracing/usage analytics disabled only for the process. Connection/DNS/UDP guards install before imports, preserving only Windows asyncio's internal socketpair. pytest fixtures/cache use task-specific workspace directories after documented sandbox token/ACL denials. Scoped approved execution was required for those existing task directories; no Windows/user-home permissions were modified. No services, paid APIs or production endpoints were used.

Exact command pattern from repository root:

`apps/backend/.venv/Scripts/python.exe .tmp_runtime_runner.py .tmp_offline_entry.py pytest tests/unit/FILE --collect-only -q -o addopts= -p pytest_asyncio.plugin --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`

Execution replaces `--collect-only -q` with `-vv --durations=5`. A 90-second faulthandler diagnostic was armed; it did not fire. The launcher captured stdout/stderr and exit/duration immediately, with a 120-second tree timeout. No timeout or test-process termination was needed. Only one heavy process ran at a time; the overall diagnostic command budget stayed far below 20 minutes (see final ledger for actual accumulated time). Other user applications remained open.

| Historical file | Collection cases | Collection exit/duration | Initial completed execution | Execution exit/duration |
|---|---:|---|---|---|
| test_observability.py | 2 | 0 / 6.625 s | 2 passed | 0 / 5.359 s |
| test_agents_individual.py | 5 | 0 / 4.156 s | 5 passed | 0 / 4.718 s |
| test_corporate_banking_engine.py | 3 | 0 / 1.015 s | 3 passed | 0 / 1.375 s |
| test_execution_engine.py | 1 | 0 / 5.437 s | 1 passed | 0 / 5.875 s |
| test_integration_framework.py | 6 | 0 / 3.609 s | 6 passed | 0 / 4.453 s |
| test_multi_agent_architecture.py | 6 | 0 / 5.437 s | 6 passed | 0 / 6.078 s |
| test_regulatory_research_and_citations.py | 5 | 0 / 3.828 s | 5 passed | 0 / 3.797 s |

Twenty-eight distinct cases executed and passed, zero failed/skipped/errors/timeouts; all external guards reported zero attempted connections. Collection is separate evidence and is not added as passes. Observability was executed first in Step 18, memory tests in Step 19, then individual agents and the remaining files. Selected observability/memory/workflow files were repeated after directly affected implementation changes; only their last completed run counts in the final ledger. This table preserves initial investigation timings.

## Findings and corrective scope

No current historical-file timeout or failure was reproduced. Current collection took 1.015-6.625 seconds including launcher and execution completed within the unchanged 120-second limits. Duration reports show bounded test bodies and cleanup, not an observed deadlock, retry storm or hanging telemetry flush. These measurements cannot identify what happened in the old 45-second runs. Plugin-autoload isolation, cleared credentials, fixture permissions and deterministic sample inputs describe today's controlled conditions, not proven historical causes. No quantitative memory-pressure causal evidence was collected.

Step 20 required no business-source or historical-test changes. Authorized corrections concerned the test execution environment and the already documented evaluation/observability/memory boundaries. No workflow engine, banking, licensing, regulatory recommendations, job/SSE persistence or retry limit was changed. The final evaluation review additionally corrected per-citation verified-status accounting and missing-state partial scores; those are Step 18 scoring changes, not historical runtime defects.

Status: historical REM-06 timeouts and earlier failure NOT REPRODUCED; current selected runtime verification RESOLVED AND VERIFIED under the controlled offline configuration. Full backend suite, DB-backed integration, real external services, live memory persistence, production telemetry and performance/soak evidence remain unverified. No full-suite or production-readiness claim is made. See AI_RUNTIME_REGRESSION_RESULTS.md for final distinct results, static checks, exact commands and retained intermediate failures.


## Step 20A recovered final checkpoint

Final saved evidence is archived in AI_RUNTIME_EXECUTION_EVIDENCE.md and reconciled in AI_RUNTIME_REGRESSION_RESULTS.md: 211 distinct passes, including 131 security and 80 runtime/evaluation/memory; successful static checks and corrected 56-case offline dry run. Earlier counts above are historical development checkpoints, not additive. No suite was repeated in recovery. Step 20B found raw SDK exception logging in the runner dataset-sync paths; see STEP_20B_AI_RUNTIME_PRE_COMMIT_REVIEW.md. Historical root causes and live verification limitations remain as stated.
