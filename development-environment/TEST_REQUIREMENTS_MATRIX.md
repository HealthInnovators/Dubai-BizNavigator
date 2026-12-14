# Test Requirements Matrix

> **Important**: `apps/backend/tests/unit/` tests are offline/mock-based, whereas `apps/backend/tests/integration/` tests require PostgreSQL (`pgvector` + `dbn_app` RLS role) per `conftest.py` and `.github/workflows/ci.yml`.

| Test Suite | Location | External Services Required | Can Run on This Machine Now? |
|---|---|---|---|
| **Offline Backend Unit Tests** | `apps/backend/tests/unit/` (13 files) | None (mocked) | ✅ **Yes** (after `uv sync`) |
| **Frontend Unit/Route Tests** | `apps/frontend/tests/frontend.test.mjs` | None (`node --test`) | ✅ **Yes** (after `npm ci`) |
| **Marketing QA Tests** | `apps/marketing/tests/*.test.mjs` | None (`node --test`) | ✅ **Yes** (after `npm ci`) |
| **PostgreSQL / RLS / Alembic** | `tests/integration/test_tenant_isolation_rls.py`, `test_pgvector_and_storage.py` | PostgreSQL 16 + `pgvector` | ❌ **No** (no Postgres/Docker) |
| **Redis / S3 / MinIO** | `tests/integration/test_api_foundation.py`, etc. | Redis 7, MinIO | ❌ **No** (no Docker) |
| **Security & Guardrails** | `tests/integration/test_security_comprehensive.py`, `test_guardrails_adversarial.py` | PostgreSQL (per CI Stage 5) | ❌ **No** (requires DB) |
| **Langfuse 56-Case Eval** | `evals/run_langfuse_evals.py --dry-run` | None in `--dry-run` | ✅ **Yes** (dry-run) |
| **Browser E2E** | None present | N/A | ❌ Not implemented |
