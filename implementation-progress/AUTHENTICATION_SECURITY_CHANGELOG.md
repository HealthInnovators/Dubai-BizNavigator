# Authentication/tenant security changelog

- Preserved JWT key/algorithm hardening, Argon2, hashed tokens and DB session/current-role checks.
- Added target-account reauthentication; tenant-bound summaries/reset/verification instead of same-email fan-out.
- Blocked email-only OIDC attachment; preserved authoritative subject links and minimal stored claims.
- Locked verification/reset/refresh/invitation consumption and serialized last-admin mutations.
- Applied configured verification centrally and active organization/user/tenant checks.
- Added fixed diagnostics/generic 422 and mailbox validation preserving Unicode/lowercase identity policy.
- Reused Redis for fail-closed deployment throttling; bounded dev/test only local state.
- Added TLS SMTP, unavailable deployment port, trusted templates, bounded/offloaded sends and no uncertain retry.
- Corrected EMAIL-02 config/allocation ordering after a saved red reproduction.
- Restricted artifact-only gates, workspace memories, generic integration authority and global webhook logs.
- Added single-flight/stale-safe frontend refresh and existing-route reauthentication/verification navigation.
- Preserved historical reports/evidence; no schema/dependency change, migration applied, service startup or Git mutation.
