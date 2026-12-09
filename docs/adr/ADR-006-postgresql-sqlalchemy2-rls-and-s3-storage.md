# Architecture Decision Record 006: PostgreSQL Persistence, SQLAlchemy 2, Row-Level Security (RLS) & S3 Artifact Storage

- **Status:** Proposed
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect, Backend Lead, DevOps Lead
- **Related Documents:** Master Project Instructions (§2, §4), SRD (§2 Layer 4, §5, §7.2), `backend/app/infrastructure/database/postgres_adapter.py`

---

## 1. Context & Identified Gap

- Inspection of `backend/app/infrastructure/database/postgres_adapter.py` reveals that `PostgresBusinessProfileRepository` ignores `self.dsn` and stores all domain records (`_startup_profiles`, `_licensing_recommendations`, `_registration_payloads`, `_banking_packages`, `_regulatory_alerts`) in volatile Python in-memory dictionaries.
- There are no SQLAlchemy 2 ORM models, no Alembic migrations, no PostgreSQL Row-Level Security (RLS) policies, no `pgvector` extension schema, no Redis rate limiting/caching, and no S3-compatible object storage adapter for generated PDFs/Markdown deliverables (`business_plan_doc_uri` in SRD §5).

## 2. Impact

- All business profiles, HITL approvals, regulatory alerts, and workspace artifacts vanish on server restart.
- Multi-tenant database isolation (Master Instructions §4, SRD §7.2) does not exist.

## 3. Decision

1. **SQLAlchemy 2 Async Engine + Alembic:** Replace the in-memory `PostgresBusinessProfileRepository` with a genuine async SQLAlchemy 2 (`asyncpg` / `psycopg` async) repository backed by PostgreSQL 16 + `pgvector`, managed via Alembic migrations.
2. **PostgreSQL Row-Level Security (RLS):**
   - Every tenant-scoped table (`tenants`, `users`, `workspaces`, `startup_profiles`, `licensing_recommendations`, `registration_payloads`, `banking_readiness_packages`, `hitl_gates`, `audit_logs`, `workspace_artifacts`, `regulatory_alerts`) carries a non-null `tenant_id UUID` column.
   - Enable `ALTER TABLE ... ENABLE ROW LEVEL SECURITY` and `FORCE ROW LEVEL SECURITY` with policies checking `tenant_id = current_setting('app.current_tenant_id', true)::uuid`.
   - Application DB session middleware executes `SET LOCAL app.current_tenant_id = :tenant_id` inside every transaction.
3. **S3-Compatible Object Storage (`ObjectStoragePort`):**
   - Implement an `S3ObjectStorageAdapter` (`aioboto3` / `boto3` async wrapper targeting AWS S3 in `me-central-1` UAE or MinIO in Docker Compose) storing rendered PDFs, MOA drafts, and workspace artifacts under `/tenants/{tenant_id}/{workspace_id}/...` with SSE-KMS/AES-256 encryption.
4. **Redis Integration:**
   - Use Redis for distributed API rate limiting, SSE pub/sub or short-lived session state caching, and banking webhook replay-protection (`Idempotency-Key` / `event_id` deduplication).

## 4. Consequences

- **Positive:** Durable multi-tenant storage enforced at both ORM and PostgreSQL kernel levels (defense-in-depth), full auditability, and scalable binary document storage.
- **Negative:** Integration test suite must spin up PostgreSQL (via Docker / testcontainers) to test real SQL + RLS policies rather than mocking everything away.
