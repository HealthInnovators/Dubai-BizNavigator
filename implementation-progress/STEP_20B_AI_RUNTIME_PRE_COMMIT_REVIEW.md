# Step 20B AI runtime pre-commit review

Verdict: BLOCKED — IMPLEMENTATION REVIEW REQUIRED

## Recovery and evidence

Expected dev/HEAD/main pointers verified before work. Existing authorized changes preserved. Steps 17-20 were not restarted. Four step reports and incremental state/register entries existed; the three aggregate AI_RUNTIME reports, final cleanup and final inventory confirmation did not exist. Recovered JSONL evidence reconciles 211 distinct passing tests. Evidence has been preserved before deletion of its temporary original. No new suite execution was needed. A privileged read-only CIM inventory after sandbox denial found no Python/pytest/uv processes; none were terminated.

## Material finding AI-RUNTIME-REVIEW-01

The non-dry-run dataset-sync paths in `apps/backend/evals/run_langfuse_evals.py` still log `error=str(exc)` for `langfuse_dataset_create_skipped` and `langfuse_dataset_item_sync_failed`. An SDK exception can contain rejected input or response details; these two paths bypass the exception-class-only sanitization applied to the observability service. This is a concrete uncovered sensitive-diagnostic boundary in the reviewed runner. No actual secret exposure was observed; live sync was not invoked. Existing tests cover service errors, not these sync diagnostics. Remediation and a focused synthetic-marker regression require review; no application change was made during finalization.

This blocks commit approval pending a focused correction/review. No thresholds or assertions were lowered and no scope expansion was implemented.

## Review coverage

Read every changed application module, both new evaluation modules, all three new test files, runner consumers, settings/fixture boundaries and all source diffs. Offline patches are scoped to sequential dry-run execution, restore interfaces and environment through context managers, clear supplied settings credentials without mutating caller settings, block socket connect/connect_ex/DNS/sendto, record attempted operations and reject a nominally successful run if attempts occurred. The thread-local socketpair allowance preserves event-loop setup. Concurrent production requests and arbitrary native/network interfaces are outside this sequential harness's guarantee; production calls do not enter it.

Dataset validation rejects malformed/empty inputs, missing required fields, invalid official sources and duplicate IDs. Scoring counts each structured citation's own verification status, rejects missing URLs and missing artifacts, links markdown to trusted evidence, and permits sample evidence only explicitly. Original numerical gates remain unchanged. CLI success/gate failure/schema-isolation error codes are 0/1/2. Sample workflow outputs and simulated cost are clearly labelled; no live result is fabricated.

Langfuse installed-interface checks and fakes cover context entry, caller exception propagation, SDK exit errors, disabled behavior, masking, metadata, trace linkage and owned-client lifecycle. ExitStack return values do not suppress caller errors. ContextVar tokens reset in finally. Flush/shutdown use a worker thread; no competing exporter was added. Actual delivery and worker shutdown under a live server are unverified. Runner dataset-sync diagnostic sanitization remains the blocker above.

Mem0 stays lazy and disabled modes avoid SDK imports. Supported MEM0_DIR and history_db_path preserve configured vector/SQL behavior; missing platform key cannot switch to OSS. Import-state directory and default analytics opt-out intentionally persist in process environment for SDK initialization. The lock protects import-state selection, not cross-process client creation. Failed imports degrade safely without repeated request-time initialization. Existing SQL fallback, tenant filters and governance code are preserved. Permission failures log exception class. Real backend persistence/tenant authorization and concurrent initialization remain unverified.

Security settings, CORS, repositories and existing security tests are unchanged from HEAD. Fresh saved security results cover 131 cases. .env.example adds writable Mem0 paths and analytics opt-out only; .gitignore adds exact default backend state/history paths. Ignore probes match those generated paths and no new source pattern is hidden. Arbitrary operator-selected paths require deployment configuration. Tests retain meaningful assertions; existing historical timeout files are unchanged. New tests use monkeypatch isolation and per-test temp paths, and saved file executions use fresh processes. No order dependency was established; arbitrary permutations were not run.

## Cleanup inventory

After evidence preservation, remove only .tmp_runtime_results.jsonl, .tmp_runtime_runner.py, apps/backend/.tmp_offline_entry.py, apps/backend/.tmp_mem0_probe.py and the two confirmed task-specific directories apps/backend/.tmp_ai_runtime_cases and apps/backend/.tmp_ai_runtime_cache. Remove the recovery-owned .tmp_finalize_reports.py after use. Directory cleanup validates resolved paths and removes enumerated children individually. Preserve .venv and existing .pytest_cache/.mypy_cache/.ruff_cache and user/application data. Final cleanup outcome is recorded below.

## Proposed commit inventory

Proposed subject (requires later approval): `fix(ai-runtime): harden offline evaluations and memory initialization`

Exact paths derived from Git status after cleanup are listed below. No dependency manifests/locks or unrelated sources belong to this inventory. Untracked files are reviewed separately. No staging, commit, push, merge, rebase, reset, stash, branch creation or main modification was performed.

Final cleanup completed: both task directories (15 and 6 children) and all five temporary files listed above removed. Pytest current symlinks were inspected, validated within the task directory and removed without following them. Existing caches and virtualenv preserved.

Inventory: 23 files; 9 tracked modifications, 14 untracked additions.

- M `.env.example`
- M `.gitignore`
- M `apps/backend/app/agents/orchestrator.py`
- M `apps/backend/app/memory/mem0_service.py`
- M `apps/backend/app/observability/langfuse_client.py`
- A (untracked) `apps/backend/evals/dataset.py`
- M `apps/backend/evals/evaluators.py`
- A (untracked) `apps/backend/evals/offline.py`
- M `apps/backend/evals/run_langfuse_evals.py`
- A (untracked) `apps/backend/tests/unit/test_evaluation_runtime.py`
- A (untracked) `apps/backend/tests/unit/test_mem0_initialization.py`
- A (untracked) `apps/backend/tests/unit/test_observability_runtime.py`
- A (untracked) `implementation-progress/AI_RUNTIME_EXECUTION_EVIDENCE.md`
- A (untracked) `implementation-progress/AI_RUNTIME_EXECUTIVE_SUMMARY.md`
- A (untracked) `implementation-progress/AI_RUNTIME_REGRESSION_RESULTS.md`
- A (untracked) `implementation-progress/AI_RUNTIME_REMEDIATION_CHANGELOG.md`
- M `implementation-progress/EXECUTION_STATE.md`
- M `implementation-progress/OPEN_ISSUE_REGISTER.md`
- A (untracked) `implementation-progress/STEP_17_LANGFUSE_FAILURE_DIAGNOSIS.md`
- A (untracked) `implementation-progress/STEP_18_LANGFUSE_EVALUATION_REMEDIATION.md`
- A (untracked) `implementation-progress/STEP_19_MEM0_INITIALIZATION_AND_COMPATIBILITY.md`
- A (untracked) `implementation-progress/STEP_20_BACKEND_RUNTIME_RELIABILITY.md`
- A (untracked) `implementation-progress/STEP_20B_AI_RUNTIME_PRE_COMMIT_REVIEW.md`

Final integrity: all requested Git commands completed successfully; diff --check clean, index empty, dev/HEAD/main unchanged. Exactly 23 paths (9 tracked modifications, 14 untracked additions); no manifests/locks/unrelated sources or temporary helpers remain. Confidentiality review found historical account-specific fixture paths, redacted in the evidence archive; selected credential/private-key signatures absent. Synthetic test markers are intentional. No actual credentials identified in proposed files. This is a source/evidence review, not proof against every possible secret encoding.
