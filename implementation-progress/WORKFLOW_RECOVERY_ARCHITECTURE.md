# Workflow recovery architecture

The requirements/design distinction and 13 failure windows are recorded in STEP_25D_DURABLE_DISPATCH_ARCHITECTURE.md. Authoritative parent BRD/PRD/SRD documents were read-only, not copied. Existing PostgreSQL job/event persistence, tenant_session/RLS, worker CLI and AsyncPostgresSaver are reused. No new schema, migration, message broker or cross-tenant privilege is added.

## Boundaries

1. SQL job metadata is the status/owner/cancellation source of truth.
2. Local asyncio tasks are transient execution/cancellation handles.
3. LangGraph checkpoints remain native SDK data; not duplicated into jobs.
4. SQL event journal orders replay by job sequence and fences appends under ownership.
5. The optional tenant-specific worker performs only first diagnostic execution. Recovery assessment is read-only, never a dispatcher.

API and worker claim the same row under conditional ownership. Worker discovery uses SKIP LOCKED and bounded candidates. References and current authorization are validated before claiming. Invalid queued references are flagged for review, preventing queue starvation. No blanket startup rewrite or cross-tenant scan occurs. Database time controls lease eligibility; expiry never proves a worker stopped.

The diagnostic runner was inspected: it publishes lifecycle events only and does not consume raw intake or invoke setup tools. Setup graph inputs cannot be reconstructed faithfully from mutable workspace rows. Side-effect caches/idempotency registries are currently process-local; remote Idempotency-Key support does not establish durable replay guarantees. Therefore company setup and all uncertain running jobs require review.

Metadata/events share SQL transactions; SDK checkpoint writes and external actions do not. Approved gate identity is rechecked against the locked metadata checkpoint, but native writers outside that protocol remain a risk. Native SDK table RLS is unresolved. Staging/production fail closed without a durable saver; dev/test can be explicitly degraded.

SSE preserves POST authentication, job cursor and ordered durable replay. A drained comment requires a reauthorized exhaustion query. Historical pauses cannot terminate unread replay. Automatic retries are bounded and client history stays in memory. Retention/deletion and browser storage need separate design.

| Issue | Classification | Remaining work |
|---|---|---|
| REM-03 | PARTIALLY RESOLVED | Only first diagnostic execution dispatch supported; setup durable inputs, crashed workers and live distributed recovery pending. |
| REM-08 | IMPLEMENTED ? LIVE VERIFICATION PENDING | Journal/replay and bounded reconnect implemented; cross-process/browser behavior, retention and performance pending. |
| REM-10 | PARTIALLY RESOLVED | Checkpoint-bound approval claim and deployment fail-closed startup added; native SDK RLS, fencing and live persistent recovery unresolved. |
| REM-14 relevant tenant scope | PARTIALLY RESOLVED | Explicit tenant/RLS and current actor/workspace checks inspected and mocked; native checkpoint RLS and live enforcement unverified. Broader issue not closed. |
| REM-20 relevant recovery/performance scope | PARTIALLY RESOLVED | Safe diagnostic first-dispatch boundary established; crash recovery and measured recovery/performance targets unresolved. Broader issue not closed. |

Company-setup queued redispatch lacks an approved immutable durable execution-input contract. Expired-owner takeover, crashed-worker execution recovery and automatic external-side-effect replay remain unsupported. Metadata leases fence job/event transactions, not native SDK checkpoint writes or in-flight external actions. Graph/job updates are separate transactions; graph/job reconciliation and persistent LangGraph restart recovery remain unverified. Native SDK checkpoint tables have no verified tenant RLS/transaction context. Live PostgreSQL transactions, locking, RLS, multi-worker execution, cross-process delivery and actual process restart were not tested. Browser behavior, executable TypeScript/ESLint checks, cursor storage across reload, retention policy and performance/RPO/RTO remain pending. No exactly-once or production-readiness claim. Historical Langfuse exit-1 and timeout causes remain unknown; live model quality, Langfuse delivery, persistent Mem0 behavior and full backend integration remain unverified.
