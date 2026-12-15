# Security remediation changelog

## Current Step 16B-16C correction - 2026-12-15

| Finding | Original defect and correction | Current evidence and residual risk | Status |
|---|---|---|---|
| REM-01A | Field/source validation bypassed display-only input hiding. Safe Settings exception rebuilding removes inputs/contexts/chains and retains field names/constant reasons. | 21 boundary combinations plus source/invalid-dotenv/startup rejection; structured/JSON/traceback/log checks. Raw third-party APIs and captured frame locals are outside the verified export boundary. | RESOLVED AND VERIFIED |
| REM-01B | Empty port passed libpq checks but failed SQLAlchemy. Use SQLAlchemy URL/dialect parsing plus existing libpq deployment policy for both URLs. | 36 new database cases plus existing defaults/secret tests; IPv6, encoded credentials and external passfile accepted offline. Login/privileges/migrations still need deployment evidence. | RESOLVED AND VERIFIED |
| REM-01C | HMAC length accepted signer-incompatible PEM/SSH. Use installed PyJWT algorithm key preparation after unchanged allowlist/length policy. | 12 key-format, 9 boundary/token/signature and 3 algorithm cases plus existing tests. Entropy/rotation/custody are operational checks. | RESOLVED AND VERIFIED |

Final current evidence is 131 distinct targeted passes, not 45 historical passes plus duplicate reruns. Syntax, Ruff, scoped/full mypy pass; full mypy covers 152 application files. Initial fixture/typing failures were corrected. [Step 16B](STEP_16B_SECURITY_REVIEW_BLOCKER_FIXES.md) and [Step 16C](STEP_16C_FINAL_SECURITY_REGRESSION.md) provide details and exact unstaged inventories. Verdict: READY WITH VERIFICATION LIMITATIONS. No staging, commit or push.

## Historical Step 16 results

The original table below records that run; Step 16A subsequently blocked REM-01 and the current corrections above resolve its three findings. Its 45 passes and 16 ignore probes remain historical evidence.

| Item | Root cause and original behavior | Change and compatibility impact | Verification and residual risk | Final status |
|---|---|---|---|---|
| REM-01 | Shared settings used development signing and database defaults in every environment | Staging and production check HMAC algorithm and byte length, deny both signing placeholders, parse runtime and migration DSNs and deny known local passwords. Development, CI and libpq external password sourcing remain usable. Root .env.example documents deployment configuration. | 27 configuration cases including sign/verify and sanitized errors. External credentials, permissions and rotation need deployment evidence. | RESOLVED AND VERIFIED |
| REM-02 | Credentialed middleware allowed all methods and headers, and origin strings lacked validation | Exact configured origins, five route methods, explicit request headers and Content-Disposition exposure. Local defaults retained. Deployments opt in to cross-origin browser access. | 18 middleware/configuration cases. P0 unsupported for the original origin-restricted default. Browser journeys and SSE delivery remain unexecuted. | RESOLVED AND VERIFIED |
| REM-17 | Dotenv and coverage rules matched only some local artifacts | Root ignore rules now cover environment variants, Python coverage and the two JS app coverage directories. Example files and tracked project inputs remain visible. | 16 Git probes plus tracked-path review. Ignore rules cannot prevent forced additions or detect all secret formats. | RESOLVED AND VERIFIED |
