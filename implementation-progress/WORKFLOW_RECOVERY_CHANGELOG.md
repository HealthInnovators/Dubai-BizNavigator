# Workflow recovery changelog ? Steps 25D?25H.1

- Investigated original requirements, existing worker and failure windows; retained unsafe recovery categories as manual review.
- Added bounded tenant-specific diagnostic discovery, current actor/workspace authorization, invalid-reference classification and shared conditional claims.
- Added opt-in serial worker dispatch and validated polling/backoff; no deployment command changed.
- Added read-only recovery assessment with fixed reason/action fields and tenant/session graph validation.
- Closed REC-01 approval-claim checkpoint race using expected_checkpoint_id under row lock.
- Made production/staging durable-checkpointer startup fail closed; retained explicit dev/test degradation and structured cleanup.
- Added bounded frontend retry, abort/timer cleanup, cursor preservation and duplicate suppression.
- During interrupted-batch review, reproduced and corrected REC-02 historical-pause replay truncation with a verified drained-journal comment.
- Added deterministic offline recovery tests and expanded hook boundary tests. Preserved earlier outputs; no successful full inventory rerun during finalization.
- No schema/dependency changes, migration execution, infrastructure startup, staging, commit or push.

Company-setup queued redispatch lacks an approved immutable durable execution-input contract. Expired-owner takeover, crashed-worker execution recovery and automatic external-side-effect replay remain unsupported. Metadata leases fence job/event transactions, not native SDK checkpoint writes or in-flight external actions. Graph/job updates are separate transactions; graph/job reconciliation and persistent LangGraph restart recovery remain unverified. Native SDK checkpoint tables have no verified tenant RLS/transaction context. Live PostgreSQL transactions, locking, RLS, multi-worker execution, cross-process delivery and actual process restart were not tested. Browser behavior, executable TypeScript/ESLint checks, cursor storage across reload, retention policy and performance/RPO/RTO remain pending. No exactly-once or production-readiness claim. Historical Langfuse exit-1 and timeout causes remain unknown; live model quality, Langfuse delivery, persistent Mem0 behavior and full backend integration remain unverified.
