# Step 18 - offline evaluation and observability remediation

Scope remains dev 5a51290 / main 184a9c6, unstaged. The historical exit-1 failure is NOT REPRODUCED; no retrospective cause is asserted. Step 17 identified independent current defects in the offline contract, dataset/scoring validation and observability error/lifecycle handling. These have narrowly scoped fixes; no thresholds, business recommendations, exporters or endpoints were changed.

## Implementation and requirements

- evals/dataset.py validates application startup-profile inputs, expected pathway/authorities, supporting official sources, nonempty datasets and unique case IDs. It raises input-free load/schema diagnostics. The existing 56-case/eight-category dataset and historical JSON reports are unchanged.
- evals/offline.py isolates default and explicitly supplied Settings, disables only offline Langfuse/Mem0, clears model/search credentials, uses NeMo's supported usage-reporting opt-out and scopes outbound connection/DNS/UDP guards around execution. The guard permits Windows internal socketpair construction only, using a thread-local flag; it does not allow arbitrary loopback services. Socket changes and environment opt-out are restored. This harness is intended for sequential evaluation, not concurrent production requests.
- The runner executes actual application workflow logic and HITL gates with sample regulatory references. Results explicitly identify deterministic_sample_workflow, offline_sample_artifacts, simulated_zero cost, and unverified live-model/server delivery. Dry-run plus sync is rejected. Load/isolation errors exit 2; genuine gate failures exit 1; passing sample gates exit 0. Non-dry-run cost is unavailable rather than measured zero, and its cost gate cannot pass without measurement. Owned SDK workers shut down in finally, including failed case execution.
- Citation scoring requires verified official evidence and rejects unverified/untrusted links. Sample references count only in explicitly labelled offline sample scoring. Markdown links must match trusted structured evidence. Missing artifacts fail schema/PII checks; empty datasets fail loading. A complete-results gate adds a completeness check without weakening existing thresholds. A real workflow with intentionally wrong ground truth fails the licensing gate.
- LangfuseObservabilityService preserves SDK APIs while preventing the previous contextmanager double-yield path from converting caller failures into generator errors. SDK context-entry failures degrade once; body failures propagate. Missing explicit secret no longer obtains an ambient potentially unmasked client. SDK errors log exception class, not potentially sensitive text. Flush runs off the event loop; shutdown closes only owned clients. Installed SDK interfaces are checked locally and external boundaries are faked, not live-connected.
- Workflow root observations and scores use the installed SDK's deterministic 32-hex trace IDs scoped to tenant/session, stable through HITL resumes. Nested observations inherit the active root. One directly affected orchestrator score-ID line and the evaluation score-ID call were updated to use the same helper; no workflow business or persistence behavior changed. Metadata allowlisting and PII masking remain active.

ADR-002 and parent/repository BRD/PRD/SRD require Langfuse, masking, official citations, tenant/session traceability and quality gates. LANGSMITH_TRACING/LANGSMITH_OTEL_ENABLED remain false. Langfuse's internal OTel bridge is retained; OTEL_SDK_DISABLED is used only in diagnostic process environments. No production tracing endpoint, residency, threshold or competing exporter was changed. The server, callbacks' real delivery, cost/latency in production, actual model accuracy and live legal evidence remain unverified.

## Current execution evidence

The bounded direct-venv command is `.venv/Scripts/python.exe .tmp_offline_entry.py direct evals/run_langfuse_evals.py --dry-run` from apps/backend, launched by the repository temporary 120-second runner. Corrected CLI: exit 0, 10.750 seconds including launcher, 56 cases, p95 0.0495 seconds; licensing/prefill/completion/PII=1, unsupported citation rate=0, simulated cost=0. All seven original gates and the additional complete-results check passed. Both the outer guard and the scoped harness reported zero external attempts. This is not a live quality or Langfuse delivery result.

Test suffix: `-vv -o addopts= -p pytest_asyncio.plugin --durations=5 --basetemp=.tmp_ai_runtime_cases -o cache_dir=.tmp_ai_runtime_cache`, through the same offline wrapper with target pytest. Tests run separately and sequentially:

| File | Collected/passed | Other outcomes | Exit | Launcher duration |
|---|---:|---|---:|---:|
| tests/unit/test_evaluation_runtime.py | 23/23 | 0 failed/skipped/errors/timeouts | 0 | 5.907 s |
| tests/unit/test_observability_runtime.py | 7/7 | 0 failed/skipped/errors/timeouts | 0 | 5.312 s |
| tests/unit/test_observability.py | 2/2 | 0 failed/skipped/errors/timeouts | 0 | 5.359 s |
| tests/integration/test_langfuse_evaluation_50_plus.py | 2/2 | 0 failed/skipped/errors/timeouts | 0 | 9.203 s |

Final combined/static verification later in this batch may supersede these per-file runs without double counting. The integration-named file uses the offline harness and needs no database. SDK signature-binding tests use the installed SDK; boundary fakes exercise actual application masking, context errors, trace linkage, disabled client, initialization and shutdown. CLI exit-code tests fake only the suite boundary; the separate wrong-ground-truth case executes the actual workflow and scorer.

Intermediate diagnostics are preserved separately: first guard blocked NeMo's internal Windows asyncio socketpair (exit 2, 13.578 seconds), fixed with the narrow allowance. Initial 22-case tests had 14 passes/8 fixture errors (7.172 seconds) due sandbox denial of the default pytest temp directory. A scoped approved run using task-specific workspace temp/cache passed 22/22 (9.906 seconds). An unprivileged follow-up after adding the real threshold test could not remove the existing elevated-token temp directory: 14 passes/9 fixture errors (6.187 seconds). The scoped rerun above passed all 23. These were sandbox fixture failures, not functional passes or skips; no permissions were changed. Later fixture-based commands consistently use scoped approved execution. No blind retry or raised execution budget was used. NeMo application-YAML/deprecation warnings remain visible and are not interpreted as proof of engine policy effectiveness.

## Status and limits

Current offline harness/scoring/lifecycle defects: RESOLVED AND VERIFIED by targeted offline evidence, pending final batch static checks. Historical REM-05 cause: NOT REPRODUCED/unknown. No live model call, paid API, Langfuse server delivery or production readiness is claimed. Frame-local exception capture, raw third-party APIs and live tenant authorization remain outside these unit-boundary checks. Endpoint/data residency and historical reports are preserved. Next authorized action: Step 19 Mem0 compatibility investigation.


## Step 20A recovered final checkpoint

Final saved evidence is archived in AI_RUNTIME_EXECUTION_EVIDENCE.md and reconciled in AI_RUNTIME_REGRESSION_RESULTS.md: 211 distinct passes, including 131 security and 80 runtime/evaluation/memory; successful static checks and corrected 56-case offline dry run. Earlier counts above are historical development checkpoints, not additive. No suite was repeated in recovery. Step 20B found raw SDK exception logging in the runner dataset-sync paths; see STEP_20B_AI_RUNTIME_PRE_COMMIT_REVIEW.md. Historical root causes and live verification limitations remain as stated.
