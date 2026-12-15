# Step 13 — production configuration

The cached settings factory previously accepted local credentials in every environment. Settings now validate deployment credentials before create_app configures logging or lifespan constructs the service container. Development/Compose and testing/CI retain their defaults. Kubernetes supplies deployment environment and secret references. The external secret contents were never accessed.

The shared signing/verification implementation uses one symmetric key. HS256, HS384 and HS512 require 32, 48 and 64 UTF-8 bytes respectively. Both shipped JWT placeholders are denied. Deployment operators must generate and rotate random keys. Size alone cannot establish randomness. [RFC 7518 §3.2](https://www.rfc-editor.org/rfc/rfc7518#section-3.2)

Runtime, checkpoint and Alembic/monitor administrative consumers require PostgreSQL URLs. Both settings are checked with offline libpq parsing, including decoded credentials. External password-file authentication remains usable. Endpoint availability, database privileges and secret-manager wiring remain operational checks. [libpq connection parameters](https://www.postgresql.org/docs/current/libpq-connect.html)

Changed app/core/config.py and tests/unit/test_config.py. The former all-environments test expected insecure deployment defaults to initialize. Its local assertions remain and new cases require staging and production to reject those defaults. Initial isolated verbose run collected 27, passed 27, failed/skipped/errors/timeouts 0, exit 0, pytest duration 0.53 s (3.16 s including launcher). One existing pytest-asyncio fixture deprecation. The first sandbox launch was denied before pytest started. Step 16 records final verification.
