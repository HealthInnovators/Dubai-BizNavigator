# Workflow recovery executive summary

Verdict: **WORKFLOW RECOVERY PARTIALLY COMPLETE**.

Safe first execution of never-claimed foundation_diagnostic jobs is implemented behind an explicitly selected tenant worker. Company setup redispatch, expired ownership takeover and crashed-worker replay remain unavailable. Existing deployments do not automatically enable the consumer. A read-only recovery endpoint explains safe next actions without resuming or exposing graph contents. Stale approval checkpoint claims are rejected under the job lock. Staging/production no longer start silently without durable checkpoints.

SSE reconnect is bounded and retains its job cursor. Final review reproduced and fixed historical approval-pause truncation; replay stops only after the server confirms the journal is drained at the delivered cursor. No browser-storage or destructive retention policy was added.

Recovered 369-case evidence is valid for its earlier source checkpoint. After the focused correction, the distinct selected inventory is 376 passing cases (347 backend, 29 frontend). Only 158 were rerun during finalization; other 218 are preserved. Syntax/Ruff and scoped/full mypy passed, full scope 154 application files. No live PostgreSQL, services, paid APIs, migration application or browser execution occurred. No staging/commit/push. Review details and exact pending inventory are in STEP_25H_RECOVERY_REGRESSION_AND_REVIEW.md.

| Issue | Classification | Remaining work |
|---|---|---|
| REM-03 | PARTIALLY RESOLVED | Only first diagnostic execution dispatch supported; setup durable inputs, crashed workers and live distributed recovery pending. |
| REM-08 | IMPLEMENTED ? LIVE VERIFICATION PENDING | Journal/replay and bounded reconnect implemented; cross-process/browser behavior, retention and performance pending. |
| REM-10 | PARTIALLY RESOLVED | Checkpoint-bound approval claim and deployment fail-closed startup added; native SDK RLS, fencing and live persistent recovery unresolved. |
| REM-14 relevant tenant scope | PARTIALLY RESOLVED | Explicit tenant/RLS and current actor/workspace checks inspected and mocked; native checkpoint RLS and live enforcement unverified. Broader issue not closed. |
| REM-20 relevant recovery/performance scope | PARTIALLY RESOLVED | Safe diagnostic first-dispatch boundary established; crash recovery and measured recovery/performance targets unresolved. Broader issue not closed. |

Company-setup queued redispatch lacks an approved immutable durable execution-input contract. Expired-owner takeover, crashed-worker execution recovery and automatic external-side-effect replay remain unsupported. Metadata leases fence job/event transactions, not native SDK checkpoint writes or in-flight external actions. Graph/job updates are separate transactions; graph/job reconciliation and persistent LangGraph restart recovery remain unverified. Native SDK checkpoint tables have no verified tenant RLS/transaction context. Live PostgreSQL transactions, locking, RLS, multi-worker execution, cross-process delivery and actual process restart were not tested. Browser behavior, executable TypeScript/ESLint checks, cursor storage across reload, retention policy and performance/RPO/RTO remain pending. No exactly-once or production-readiness claim. Historical Langfuse exit-1 and timeout causes remain unknown; live model quality, Langfuse delivery, persistent Mem0 behavior and full backend integration remain unverified.
