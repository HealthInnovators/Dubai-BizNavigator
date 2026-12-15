# Step 16B - security review blocker fixes

Date: 2026-12-15. Authorized continuation on dev at 614d27a; main remains 184a9c6. The Step 16A review is preserved as historical evidence. This report covers the three approved REM-01 corrections, not a repeat of the backend baseline.

## Recovery and reproduction

Read the ten requested checkpoint/security reports, inspected all existing tracked changes and the untracked CORS test, and checked Settings consumers in web startup, worker startup, Alembic, runtime database setup, checkpointer use and monitoring. All eight requested Git commands initially returned the expected state: five tracked modifications, 22 untracked paths, empty index and clean diff whitespace. Approved read-only CIM inventory returned no Python/uv test processes. No process was terminated as stale. Two task-owned executable searches were interrupted after their results proved unhelpful; these were searches, not test runners or user applications.

The existing uv executable was outside PATH in the existing Python tools directory. Sandbox access required escalation; no environment setup, installation or sync occurred. Initial launch attempts did not execute the reproduction: a PowerShell quoting error and then missing uv on PATH. A first post-edit probe confirmed safe errors and rejection, but exited 1 because it still expected PEM acceptance. The corrected reproduction explicitly reconstructs the prior parser/validator operations in isolation; it does not claim a full pre-fix application run. It exited 0 in 1.109 seconds including launcher:

- Installed Pydantic 2.14.4 / pydantic-settings 2.16.4: an ordinary field ValueError with hide_input_in_errors enabled retained the unique synthetic credential marker in both errors() and json().
- Prior urlsplit plus libpq operations accepted a password-free URL with an empty explicit port. Installed SQLAlchemy make_url rejected it; the corrected validator also rejected it.
- A synthetic PEM certificate-shaped value exceeded the prior HS256 byte minimum. Installed PyJWT 2.15.1 prepare_key rejected it as an HMAC key.

Temporary reproduction and bounded-launcher files were removed after execution; permanent regression tests retain the behavioral coverage. No production key, password or secret-manager value was accessed.

## REM-01A - structured validation diagnostics

**Original defect/root cause.** Earlier field failures and data-dependent default failures bypassed the existing deployment model error helper. Pydantic's display-only hiding did not remove structured input or exception context. Existing pattern-based logging redaction cannot reliably remove arbitrary malformed configuration values.

**Solution.** config.py now constructs ConfigurationValidationError, a ValidationError subclass, with input=None, no original ctx, and no raw validation URL. It preserves known field names and nested numeric positions, replacing unknown location strings. Common field-type/bounds failures use fixed safe reasons; CORS validators emit application-owned constant custom messages. A wrap model validator sanitizes field/model errors; the Settings initializer separately handles validation and SettingsError and UnicodeError source failures. Both raise their replacement outside the except block, removing the retained raw context/cause rather than merely hiding its display. Invalid configuration still fails startup.

Direct Settings(), cached get_settings(), and Settings.model_validate() were exercised with CORS credentials, nested invalid list elements, malformed origin JSON, invalid JWT/database values, multiple simultaneous field errors and invalid environment/default evaluation. Standard traceback formatting, str/repr, errors(), json(), captured structured-error logging and startup rejection logs contain no synthetic marker. Cause and context are None. The source-failure test injects a SettingsError with a credential-bearing cause to verify this boundary; it is not evidence that a real environment source failed. CORS NoDecode leaves actual malformed origin JSON parsing inside the validated boundary. Final review also covered malformed dotenv UTF-8: UnicodeError can occur before Pydantic wraps a source failure and can retain rejected bytes. The initializer sanitizes that specific parsing exception; an actual synthetic malformed dotenv regression passes. This is part of REM-01A, not unrelated scope expansion.

The web app obtains settings before configuring logging or constructing its service container. Worker and Alembic entry points use the same factory. No startup/security/logging source edit was necessary. The startup regression invokes the real create_app() and captures a caller logging its failure; the application itself does not log rejected configuration before construction.

**Compatibility/limits.** Existing keyword construction, field types, environment names, dotenv sourcing, cache semantics and catches for ValidationError remain supported. Errors are intentionally less data-rich. Model validation may use Pydantic's own outer exception type with sanitized details, so consumers should catch ValidationError, not depend on subclass identity. Raw third-party validation exceptions outside these boundaries are not globally sanitized. Unused raw JSON deserialization APIs can fail before model validators; they are not application startup entry points or a supported safe error-export boundary. model_construct/model_copy updates and later mutation bypass validation by Pydantic design and are not used to initialize deployment settings. Traceback collectors that explicitly capture frame locals can expose input independently of exception details; ordinary logging/traceback output is the verified boundary. No universal raw-Pydantic or debugger-local redaction claim is made.

**Evidence/status.** 21 boundary combinations, a source-failure case, an actual invalid-UTF-8 dotenv case and a real startup rejection case, plus database/JWT secret-safe checks, pass in the final 86-case file. RESOLVED AND VERIFIED within the inspected application boundaries.

## REM-01B - database parser compatibility

**Original defect/root cause.** Libpq and urllib accepted an empty explicit port that SQLAlchemy rejected. Runtime and Alembic both consume SQLAlchemy psycopg URLs; checkpointer use also needs standard libpq conversion.

**Solution.** The shared validator now uses installed SQLAlchemy make_url and PGDialect_psycopg.create_connect_args, then existing libpq parsing and deployment credential policy. These are parsing/argument construction operations and do not create an engine, open a password file or connect. Invalid numeric ranges, unsupported schemes, missing hostname/user/database, whitespace/fragments and shipped passwords remain rejected. The only supported driver scheme remains postgresql+psycopg, matching runtime, migration and the psycopg_dsn conversion. No alternate driver was introduced.

**Evidence.** Both fields reject empty/non-numeric/zero/negative/oversized ports and missing database information. Both accept omitted/explicit ports, IPv6 hosts, percent-encoded credentials and external passfile authentication. Accepted examples also traverse the actual installed dialect argument builder. Unsupported PostgreSQL and SQLite schemes, absent user/host and encoded shipped password remain rejected. The new file supplies 36 database cases; existing configuration cases additionally exercise shipped defaults and redacted errors.

**Compatibility/limits.** No inline password is required. External authentication remains available; passfile readability, login, DNS, privileges and migrations require live deployment verification. Host/user/database requirements and the psycopg-only scheme are retained from the approved prior policy, not inferred from a development hostname. Multi-host/service-only architectures were not newly introduced. RESOLVED AND VERIFIED for supported application URL formats.

## REM-01C - JWT signer compatibility

**Original defect/root cause.** HMAC length is necessary but does not establish signer compatibility. PyJWT rejects PEM/SSH asymmetric material even when long enough.

**Solution.** After the existing deployment allowlist, placeholder denial and 32/48/64 UTF-8 byte minimums, call installed PyJWT's algorithm-specific prepare_key using the exact untrimmed key supplied to application signing. InvalidKeyError becomes a constant field-specific diagnostic; the outer settings boundary removes its raw exception context. No cryptography, token verification, algorithm allowlist or supported signing mode was reimplemented or expanded. The inspected application intentionally uses symmetric HS256/384/512 deployment signing, not an asymmetric signing mode.

**Evidence.** Nine cases exercise just-below/exact/above minimums across all algorithms, real token creation/decoding and rejection with a different signing key. Twelve cases first confirm PyJWT rejects synthetic certificate/public/private PEM and SSH representations, then confirm Settings rejects the same values with safe errors. Three unsupported-algorithm cases reject none, RS256 and an unknown name. Existing configuration tests exercise algorithm boundaries and sign/verify as well. No signer behavior was mocked.

**Compatibility/limits.** Development/testing retain the previously authorized local defaults; deployment credential policy applies to staging/production. Length/preparation cannot prove entropy, key custody or rotation. No algorithm confusion or signature-verification change was introduced. RESOLVED AND VERIFIED.

## Files and combined review

Changes in this continuation: app/core/config.py; new tests/unit/test_config_security_regressions.py; and the existing untracked tests/unit/test_cors.py to isolate the environment-default fixture with _env_file=None. Paths in this paragraph are relative to apps/backend. Reports comprise this file, Step 16C, execution state, issue register, changelog and executive summary. All are within the authorized scope. Prior main.py, test_config.py, .gitignore and .env.example changes remain intact.

Reinspection found no new dependency, circular import, external connection, broad exception suppression, authentication bypass, changed JWT verification, duplicate hand-written SQLAlchemy parser or unrelated functionality change. Heavy imports are already installed and lazy in deployment validation; valid-settings validation does not build error data. Existing frontend/CORS middleware behavior is preserved. Settings errors remain fail-fast; multiple field failures remain visible, while deployment model checks still stop at the first failed policy requirement.

The first new-test development run collected 85: 84 passed and one failed (12.328 seconds including launcher, pytest 10.22 seconds, exit 1). The startup fixture imported main, which initialized the settings cache before environment mutation. Clearing it after import fixed the test setup. This was not an implementation bypass. Final Step 16C runs supersede that development result: 131 distinct targeted passes, including all 86 new cases. Historical 45-pass and ignore-probe evidence is not added to the new total. See [Step 16C](STEP_16C_FINAL_SECURITY_REGRESSION.md) for final commands, checks and inventories.
