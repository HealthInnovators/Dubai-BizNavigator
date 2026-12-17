# Authentication security regression results

AUTHENTICATION_SECURITY_EXECUTION_EVIDENCE.jsonl has 66 parseable records: 65 child verification commands plus one source/runner context. Prior committed recovery47/persistence72 archives remain unchanged. Original SMTP22 (2.172 seconds, exit0, guard0) and interrupted auth20 (14.250 seconds, exit0, guard0) are retained, not added again.

Final selected inventory is **398 backend cases across12 files plus32 frontend =430**. This is collected from saved case identifiers/all-pass summaries, not historical376 +SMTP22. New files contribute auth51/tenant31/email25 =107; nine selected previous files contribute291. Previous347 inventory was recovered, not rerun wholesale: remaining56 historical cases in nine files were not rerun and are not included in430. No complete backend suite claim.

Existing291 ran before final auth-only account-binding tightening; directly affected files were subsequently rerun. Final static verification covers all source. Not every selected case ran after every last edit. Final test-local import sorting and suppression of an already-caught ValueError chain are non-behavioral follow-ups. Node32 is previous29 plus three actual refresh-function boundary cases, not browser/React integration or TypeScript compilation.

| Suite (backend paths relative to apps/backend) | Collected | Passed | Failed | Skipped | Errors | Timeouts | Exit | Launcher seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `tests/unit/test_authentication_security.py` | 51 | 51 | 0 | 0 | 0 | 0 | 0 | 13.032 |
| `tests/unit/test_email_delivery.py` | 25 | 25 | 0 | 0 | 0 | 0 | 0 | 7.375 |
| `tests/unit/test_tenant_authorization_security.py` | 31 | 31 | 0 | 0 | 0 | 0 | 0 | 7.453 |
| `tests/unit/test_workflow_recovery.py` | 59 | 59 | 0 | 0 | 0 | 0 | 0 | 9.313 |
| `tests/unit/test_workflow_persistence.py` | 70 | 70 | 0 | 0 | 0 | 0 | 0 | 7.937 |
| `tests/unit/test_config.py` | 27 | 27 | 0 | 0 | 0 | 0 | 0 | 1.484 |
| `tests/unit/test_cors.py` | 18 | 18 | 0 | 0 | 0 | 0 | 0 | 6.860 |
| `tests/unit/test_config_security_regressions.py` | 86 | 86 | 0 | 0 | 0 | 0 | 0 | 7.218 |
| `tests/unit/test_mem0_initialization.py` | 10 | 10 | 0 | 0 | 0 | 0 | 0 | 1.875 |
| `tests/unit/test_mem0_privacy_and_tools.py` | 4 | 4 | 0 | 0 | 0 | 0 | 0 | 3.610 |
| `tests/unit/test_integration_framework.py` | 6 | 6 | 0 | 0 | 0 | 0 | 0 | 4.250 |
| `tests/unit/test_observability_runtime.py` | 11 | 11 | 0 | 0 | 0 | 0 | 0 | 4.781 |
| Node frontend: three test files | 32 | 32 | 0 | 0 | 0 | 0 | 0 | 0.328 |

Selected backend launcher sum 75.188 seconds; frontend 0.328 seconds. Startup-inclusive launcher and framework-internal durations both remain in raw outputs. All selected final runs exit0 with zero failures/skips/errors/timeouts. All selected pytest outputs report OFFLINE_GUARD outbound_attempts=0. Aggregate recorded pytest launcher time including development/red runs remains below15 minutes.

## Intermediate results preserved

Original auth7 had six failures/one pass: switch/lock/type expectations exposed gaps; one OIDC fake was incomplete and corrected, not called a complete takeover reproduction. AUTH-04 initial rejection test already passed: hardening is source-supported, not a fabricated red result. One tenant cache test used invalid synthetic provider metadata; fixture corrected without removing assertions. EMAIL-02 red run selected1/collected25,24 deselected, failed1, exit1,10.266 seconds; final full25 passes. Initial Ruff and SMTP/SMTP_SSL mypy type failures remain recorded. No meaningful assertions removed or skips added.

## Static/migration/frontend boundary

Syntax24 files exit0/0.422s; Ruff lint24 exit0/0.141s; format24 exit0/0.125s; scoped mypy21 application files exit0/31.297s; full mypy156 exit0/6.719s. Exact commands retained. Existing unused mem0 mypy section and dependency warnings retained, not failures. Installed frontend tsc/ESLint absent; no install. Node TS stripping is not type checking.

No migration changed. Existing7c20d2510001 ancestry/offline upgrade/downgrade SQL tests are in persistence70's passing file. No migration applied and no live PostgreSQL results claimed. Database-dependent auth/RBAC/RLS integration files were not run using mocks/SQLite and falsely called database integration.

Pre-import socket guards block DNS/connect/sendto but preserve event-loop local socketpair operations. Child keys/telemetry are disabled; later child auth/SMTP settings explicitly synthetic. These diagnostic patches never affect production. Runner/guard source and final fingerprints are retained before cleanup.

Real email delivery, approved provider/sender configuration and delivery reliability remain unverified. SMTP acceptance is not confirmed delivery. Socket timeouts are per operation, not a hard wall-clock DNS/SMTP deadline. Four sends per adapter are bounded, but cancellation cannot undo an already-running thread or uncertain acceptance. Infrastructure admission/capacity remain deployment checks. Complete OIDC state/nonce/PKCE/code flow and explicit authenticated new-provider linking are not implemented. Redis distribution/failover and proxy trust, actual PostgreSQL transactions/locking/concurrent token consumption/RLS, native checkpoint-table isolation, browser integration, executable TypeScript/ESLint, field encryption, performance and production readiness remain pending. Subsequent requests check DB session revocation; in-flight work and multi-tab refresh do not have an immediate global revocation guarantee. Existing localStorage/XSS exposure is unchanged. No exactly-once or universal SDK-log-sanitization claim.

Earlier limitations remain: historical Langfuse exit-1/timeout causes unknown; live model quality, Langfuse delivery, persistent Mem0/vector behavior and full backend integration unverified. Company-setup durable inputs/redispatch, expired-owner takeover, crashed-worker recovery, checkpoint/external-effect fencing, external idempotency, graph/job reconciliation, cross-process/restart verification, browser cursor persistence, event retention and recovery/performance targets remain unfinished. No general workflow recovery was expanded.
