# Step 26 Authentication and identity investigation

Clean checkpoint verified: dev 64d98a033b095037ae3a91a54794e0bdbd8b0d39; main 184a9c6; empty index. Parent BRD/PRD/SRD read directly from DOCX XML, read-only. BRD requires privacy; PRD requires TLS, encrypted fields and database tenant isolation; SRD requires OAuth2/JWT, rate limiting and checkpoint RLS. Existing security/audit/traceability and workflow reports distinguish those targets from unverified infrastructure. No requirement to buy a particular email provider or introduce a new identity framework was found.

Registration creates a tenant-local User and admin membership, hashes an Argon2 password, stores a SHA256 digest of a 36-byte random verification token, and issues a DB-bound JWT/opaque refresh pair. Admin role is server-selected; extra request fields are forbidden. Public lookup functions discover tenant scope, then tenant_session binds SET LOCAL. Verification/reset select purpose-specific digest tables; reset revokes DB sessions. Login validates password and current membership. Every API access resolves the current role from an active DB session rather than trusting JWT role. Logout revokes JTI. OIDC is an ID-token ingestion adapter, not a completed authorization-code/state/nonce/PKCE browser flow. Workspace ownership/share and route permissions are separate checks.

| ID | Classification at investigation | Source finding | Selected action |
|---|---|---|---|
| AUTH-01 | VERIFIED DEFECT | auth.switch_organization derives foreign membership by email without verifying current email ownership; unverified membership lists also reveal other organizations | Require verified ownership before switching; restrict unverified summaries |
| AUTH-02 | VERIFIED DEFECT | oidc_callback links by email regardless of verified claim; bool("false") is true | Require strict verified claim and preserve provider-subject binding |
| AUTH-03 | VERIFIED DEFECT | Verification/reset/refresh rows are read without lock before single-use mutation | Lock selected rows in the existing transaction; live contention pending |
| AUTH-04 | VERIFIED DEFECT | decode_access_token and OIDC interpolate raw validation errors/chains | Fixed diagnostics and required access claims; no signing-policy weakening |
| AUTH-05 | VERIFIED DEFECT | EMAIL_VERIFICATION_REQUIRED gates login but issued registration/session access can bypass it | Apply verification requirement at authenticated dependency |
| AUTH-06 | ARCHITECTURAL LIMITATION | No auth route rate limiter; existing rate limit is external-connector process-local | Existing Redis dependency with atomic bounded counter, deployment fail closed; local dev/test only |
| EMAIL-01 | VERIFIED DEFECT | AppContainer always composes logging email even when provider configured | Configurable stdlib TLS SMTP adapter and explicit unavailable deployment adapter; no live send |
| TENANT-01 | VERIFIED DEFECT | Current role checks omit active Organization; tenant_session clears context before automatic commit flush | Active-org filters and flush before context reset |

Existing hashed tokens and separate tables require no destructive migration. Existing cross-tenant same-email credential synchronization is retained as identity policy but depends on actual email ownership; no new global user model is introduced. Live RLS, concurrent consumption, OIDC browser flow, field encryption and delivery reliability are not established by mocked tests. Findings will be updated with actual regression evidence in Step 30.


## Final Step30 disposition

Original investigation preserved. Final review uses stricter binding than initial selected approach: target-password proof, token-bound mutation and explicit new-provider linking instead of email-only association. Established subject login remains supported.

| ID | Verified impact / affected component | Correction | Evidence and limit |
|---|---|---|---|
| AUTH-01 | auth.py switch_organization trusted same-email discovery; verify_email/confirm_password_reset propagated changes across accounts; summaries revealed foreign organizations | Target-account password reauthentication and verified association; tenant-bound summaries and mutations | Positive/negative switch, fresh role, bound-token and summary tests; no global identity graph invented |
| AUTH-02 | oidc.verify_id_token coerced truthy verification; auth.oidc_callback linked by unverified/email-only identity | Strict JSON verification, no new email-only attachment, existing subject authoritative, relink rejection and minimal stored claims | Offline RSA/issuer/audience/expiry and claim tests; browser flow/explicit linking deferred |
| AUTH-03 | identity_repo token/refresh/invitation selection lacked consumption locks | FOR UPDATE in existing transaction; purpose/account/expiry checks and atomic password/session mutation retained | Lock/replay/success/binding/write-failure contracts; no actual database contention proof |
| AUTH-04 | JWT/OIDC raw errors and default request validation could reveal rejected input; auth email fields lacked syntax validation | Fixed diagnostics/chains, required access claims, generic 422 and shared mailbox validation preserving Unicode/lowercase identity policy | ASGI/rejection/normalization tests; existing JWT signing policy unchanged |
| AUTH-05 | EMAIL_VERIFICATION_REQUIRED only gated login | Enforce configured policy in DB-backed authenticated dependency | Current-role/verification tests; flag remains optional by existing policy |
| AUTH-06 | No auth throttle; connector limiter was not distributed auth protection | Existing Redis atomic TTL counter, deployment fail closed, bounded local dev/test only | Mock Redis/local tests; distributed Redis/proxy/load pending |
| AUTH-07 | Parallel member changes could each pass last-admin count | Serialize member removal/demotion on active organization row | SQL lock contract; live contention pending |
| AUTH-08 | Concurrent/stale browser refresh could replay or overwrite another session | Per-token single-flight plus current storage checks; cold navigation for identity transitions | Three actual-function Node tests; cross-tab/browser pending |
| EMAIL-01 | AppContainer always selected logging auth delivery | TLS SMTP, explicit deployment-unavailable port, trusted templates, offloading, bounded sends and safe failures | Original22 retained within final25; no actual email/delivery |
| EMAIL-02 | Invalid SMTP config failed after subsystem allocation | Validate email before database/storage composition | Saved one-case red reproduction; final allocation-order test passes |
| TENANT-01 | Current role lacked active-org predicate; tenant context cleared before possible commit flush | Current org/user/tenant checks; flush before clearing SET LOCAL | Predicate/flush/rollback contracts; live RLS pending |
| TENANT-02 | Artifact shares exposed gate state; memory lacked current workspace checks | Artifact detail denial/list redaction; route/service/repository scope checks, unfiltered-search and mutation filters | Positive/negative API/SQL tests; live Mem0/storage pending |
| TENANT-03 | Integration proxy trusted tenant/workspace/approval fields, global webhook access and unscoped HTTP cache keys | Trusted scope/edit checks, tenant-namespaced keys, generic banking/auth-mail restrictions, platform-only global webhook logs | Endpoint/permission/cache tests; no remote idempotency or direct-SDK cache-isolation claim |

No schema change; database/provider/browser assumptions remain unverified. See final architecture and Step30 review.
