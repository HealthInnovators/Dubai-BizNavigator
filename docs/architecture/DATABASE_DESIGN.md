# Dubai BizNavigator — Database & Storage Design

- **Version:** 1.0
- **Date:** 2026-12-08
- **Target Engines:** PostgreSQL 16 (`pgvector` enabled), Redis 7+, S3-Compatible Object Storage (AWS S3 `me-central-1` / MinIO)
- **ORM & Migrations:** SQLAlchemy 2 (Async) + Alembic + `langgraph-checkpoint-postgres` (`AsyncPostgresSaver`)

---

## 1. Entity-Relationship Diagram (Database Entity Map)

All tenant-owned tables contain a mandatory `tenant_id UUID NOT NULL` column protected by PostgreSQL Row-Level Security (`FORCE ROW LEVEL SECURITY`).

```mermaid
erDiagram
    TENANTS ||--o{ USERS : employs
    TENANTS ||--o{ WORKSPACES : owns
    USERS ||--o{ WORKSPACES : creates
    WORKSPACES ||--|| STARTUP_PROFILES : defines
    WORKSPACES ||--o{ LICENSING_RECOMMENDATIONS : receives
    WORKSPACES ||--o{ REGISTRATION_PAYLOADS : prepares
    WORKSPACES ||--o{ BANKING_READINESS_PACKAGES : compiles
    WORKSPACES ||--o{ HITL_GATES : pauses_at
    WORKSPACES ||--o{ WORKSPACE_ARTIFACTS : stores
    WORKSPACES ||--o{ REGULATORY_ALERT_IMPACTS : receives
    REGULATORY_ALERTS ||--o{ REGULATORY_ALERT_IMPACTS : maps_to
    REGULATORY_SOURCES ||--o{ REGULATORY_ALERTS : triggers
    TENANTS ||--o{ AUDIT_LOGS : records

    TENANTS {
        uuid id PK
        varchar name
        varchar slug UK
        varchar status
        jsonb settings
        timestamptz created_at
    }

    USERS {
        uuid id PK
        uuid tenant_id FK
        varchar email UK
        varchar password_hash
        varchar full_name
        varchar role
        boolean is_active
        timestamptz created_at
    }

    WORKSPACES {
        uuid id PK
        uuid tenant_id FK
        uuid owner_user_id FK
        varchar session_id UK
        varchar langgraph_thread_id UK
        varchar status
        varchar current_gate_state
        varchar selected_pathway
        varchar selected_authority
        timestamptz created_at
        timestamptz updated_at
    }

    STARTUP_PROFILES {
        uuid id PK
        uuid tenant_id FK
        uuid workspace_id FK
        varchar company_name
        varchar industry_sector
        text business_activity
        jsonb activity_codes
        varchar revenue_model
        boolean uae_local_trade
        int visa_quota_needed
        varchar office_preference
        text founders_summary_redacted
        jsonb founder_kyc_hashes
        timestamptz created_at
        timestamptz updated_at
    }

    LICENSING_RECOMMENDATIONS {
        uuid id PK
        uuid tenant_id FK
        uuid workspace_id FK
        varchar pathway
        varchar recommended_authority
        varchar licence_type
        numeric estimated_cost_aed_min
        numeric estimated_cost_aed_max
        int visa_capacity
        text mainland_trading_notes
        jsonb source_urls
        numeric score_total
        varchar langfuse_trace_id
        timestamptz created_at
    }

    REGISTRATION_PAYLOADS {
        uuid id PK
        uuid tenant_id FK
        uuid workspace_id FK
        varchar target_authority
        varchar licence_category
        varchar licence_track
        jsonb trade_name_candidates
        jsonb activity_codes
        jsonb shareholding_structure
        jsonb moa_inputs
        boolean hitl_approved
        timestamptz approved_at
        uuid approved_by_user_id
        timestamptz created_at
    }

    BANKING_READINESS_PACKAGES {
        uuid id PK
        uuid tenant_id FK
        uuid workspace_id FK
        varchar bank_partner_id
        jsonb kyc_kyb_checklist
        varchar business_plan_s3_key
        jsonb financial_projection_12m
        numeric readiness_score
        boolean hitl_approved
        timestamptz approved_at
        varchar partner_submission_id
        varchar partner_status
        timestamptz created_at
    }

    HITL_GATES {
        uuid id PK
        uuid tenant_id FK
        uuid workspace_id FK
        varchar gate_type
        varchar status
        jsonb payload_snapshot
        uuid decided_by_user_id
        text decision_notes
        timestamptz decided_at
        timestamptz created_at
    }

    WORKSPACE_ARTIFACTS {
        uuid id PK
        uuid tenant_id FK
        uuid workspace_id FK
        varchar vfs_path
        varchar content_type
        varchar s3_object_key
        varchar sha256_checksum
        int version
        timestamptz created_at
    }

    REGULATORY_SOURCES {
        uuid id PK
        varchar source_key UK
        varchar authority
        varchar jurisdiction
        varchar category
        varchar source_url
        varchar last_content_hash
        timestamptz last_checked_at
    }

    REGULATORY_ALERTS {
        uuid id PK
        uuid source_id FK
        varchar authority
        text change_summary
        date effective_date
        varchar source_url
        varchar langfuse_trace_id
        timestamptz created_at
    }

    REGULATORY_ALERT_IMPACTS {
        uuid alert_id PK,FK
        uuid workspace_id PK,FK
        uuid tenant_id FK
        boolean acknowledged
        timestamptz acknowledged_at
    }

    AUDIT_LOGS {
        uuid id PK
        uuid tenant_id FK
        uuid actor_user_id
        uuid workspace_id
        varchar event_type
        varchar resource_type
        varchar resource_id
        varchar langfuse_trace_id
        jsonb details_redacted
        varchar ip_address
        timestamptz created_at
    }
```

---

## 2. Specialized Runtime Storage Schemas

### 2.1 LangGraph PostgreSQL Checkpointer Tables (`AsyncPostgresSaver`)
Managed automatically via `await checkpointer.setup()`:
- `checkpoints` (`thread_id`, `checkpoint_ns`, `checkpoint_id`, `parent_checkpoint_id`, `type`, `checkpoint` JSONB, `metadata` JSONB)
- `checkpoint_blobs` (`thread_id`, `checkpoint_ns`, `channel`, `version`, `type`, `blob` BYTEA)
- `checkpoint_writes` (`thread_id`, `checkpoint_ns`, `checkpoint_id`, `task_id`, `idx`, `channel`, `type`, `blob` BYTEA)

**Tenant Isolation Keying:** Every `thread_id` is deterministically formatted as `"{tenant_id}:{session_id}"`, and middleware verifies ownership of `session_id` against `workspaces.tenant_id` before any checkpointer read/write.

### 2.2 Vector Store (`pgvector`) & Mem0 Collections
- Extension: `CREATE EXTENSION IF NOT EXISTS vector;`
- **Regulatory Knowledge Index (`regulatory_embeddings`):** Stores chunked official UAE statutes, DET activity codes, FTA VAT/CIT guides, and Free Zone fee schedules (`embedding vector(1536)` + `source_url` + `effective_date` + `authority`) for grounded RAG retrieval.
- **Mem0 Tenant-Isolated Memory (`mem0_memories`):** Managed by `Mem0MemoryAdapter` backed by PostgreSQL `pgvector`. Every record carries `tenant_id` and `workspace_id` metadata filters and undergoes pre-write PII redaction (**ADR-005**).

### 2.3 S3-Compatible Object Storage Layout
- Bucket: `dbn-artifacts-{env}` (Encrypted with AES-256 / SSE-KMS in `me-central-1` UAE).
- Key Structure: `tenants/{tenant_id}/workspaces/{workspace_id}/artifacts/v{version}/{filename}`
- Stored Files:
  - `licensing_matrix.md` & rendered `.pdf`
  - `registration_payload.json`
  - `business_plan.md` & rendered `.pdf`
  - `compliance_checklist.md`
- Never stores unredacted raw passport scans or unmasked IBANs in plain object metadata.

### 2.4 Redis Keyspaces
- `ratelimit:{tenant_id}:{endpoint}:{window}` — Sliding window / token-bucket API & LLM cost protection.
- `webhook:seen:{partner_id}:{event_id}` — 72-hour replay protection TTL for corporate banking webhooks.
- `regsearch:cache:{sha256(query+domains)}` — Short TTL (15m) cache for Tavily UAE portal queries.

---

## 3. PostgreSQL Row-Level Security (RLS) Policy Template

Every tenant-scoped table applies strict kernel-level isolation:

```sql
ALTER TABLE workspaces ENABLE ROW LEVEL SECURITY;
ALTER TABLE workspaces FORCE ROW LEVEL SECURITY;

CREATE POLICY tenant_isolation_workspaces ON workspaces
    USING (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid)
    WITH CHECK (tenant_id = NULLIF(current_setting('app.current_tenant_id', true), '')::uuid);
```

### Session Transaction Binding Rule
The async database dependency executes inside every request transaction:
```sql
SELECT set_config('app.current_tenant_id', :tenant_id, true);
```
Because `is_local = true`, PostgreSQL automatically resets the setting on transaction commit/rollback, preventing connection-pool tenant bleed under PgBouncer/SQLAlchemy pooling.
