# Authentication/tenant security executive summary

Verdict: AUTHENTICATION AND TENANT SECURITY PARTIALLY COMPLETE.

Implemented narrow account-binding/token-locking/diagnostic/rate-limit/SMTP/resource guards while retaining JWT/Argon2. Matching email alone no longer authorizes switching, reset fan-out or new OIDC attachment. Target-account credentials remain supported through existing login; explicit provider linking and complete browser OIDC require further design. Existing subject login is preserved.

SMTP is configurable, TLS-verified and bounded, with explicit unavailability if deployment mail is unconfigured. No real email/provider call. Artifact-only sharing cannot reveal gates/workflow history or memory; generic proxy authority is restricted. No general workflow recovery expansion.

Selected verification398 backend +32 frontend =430 at documented source boundaries. Not376 historical plus22. Syntax/Ruff24, scoped mypy21 and full mypy156 pass. Prior47/72 archives unchanged. No schema/dependency changes/migrations applied. Exact inventory/audit in Step30.

| Issue | Classification | Evidence boundary |
|---|---|---|
| REM-01 | RESOLVED AND VERIFIED within prior offline configuration boundary | Existing settings/JWT deployment hardening retained; no full infrastructure claim. |
| REM-02 | RESOLVED AND VERIFIED within prior offline CORS boundary | Existing allowlists retained; 18 CORS cases pass. |
| REM-04 | IMPLEMENTED — LIVE VERIFICATION PENDING | Secure configurable SMTP and explicit deployment unavailability; no real delivery. |
| REM-12 | DEFERRED | Field encryption/key custody/backfill not implemented here. |
| REM-14 | PARTIALLY RESOLVED | Scoped identity/resource corrections tested offline; live RLS and SDK isolation pending. |
| REM-18 | ENVIRONMENT LIMITATION | Node/source checks completed; browser/TypeScript/ESLint execution pending. |
| REM-03 / REM-10 | PARTIALLY RESOLVED | Prior workflow recovery limitations unchanged. |
| REM-08 | IMPLEMENTED — LIVE VERIFICATION PENDING | Prior SSE verification limitations unchanged. |
| Relevant REM-20 scope | PARTIALLY RESOLVED | Recovery/performance unmeasured; broader issue remains open. |

Real email delivery, approved provider/sender configuration and delivery reliability remain unverified. SMTP acceptance is not confirmed delivery. Socket timeouts are per operation, not a hard wall-clock DNS/SMTP deadline. Four sends per adapter are bounded, but cancellation cannot undo an already-running thread or uncertain acceptance. Infrastructure admission/capacity remain deployment checks. Complete OIDC state/nonce/PKCE/code flow and explicit authenticated new-provider linking are not implemented. Redis distribution/failover and proxy trust, actual PostgreSQL transactions/locking/concurrent token consumption/RLS, native checkpoint-table isolation, browser integration, executable TypeScript/ESLint, field encryption, performance and production readiness remain pending. Subsequent requests check DB session revocation; in-flight work and multi-tab refresh do not have an immediate global revocation guarantee. Existing localStorage/XSS exposure is unchanged. No exactly-once or universal SDK-log-sanitization claim.

Earlier limitations remain: historical Langfuse exit-1/timeout causes unknown; live model quality, Langfuse delivery, persistent Mem0/vector behavior and full backend integration unverified. Company-setup durable inputs/redispatch, expired-owner takeover, crashed-worker recovery, checkpoint/external-effect fencing, external idempotency, graph/job reconciliation, cross-process/restart verification, browser cursor persistence, event retention and recovery/performance targets remain unfinished. No general workflow recovery was expanded.
