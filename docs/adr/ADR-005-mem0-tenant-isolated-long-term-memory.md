# Architecture Decision Record 005: Tenant-Isolated Long-Term Memory with Mem0 & pgvector

- **Status:** Proposed
- **Date:** 2026-12-08
- **Decision Makers:** Principal Software Architect, Senior AI Engineer
- **Related Documents:** Master Project Instructions (§2, §4), PRD (§5), SRD (§2 Layer 4, §7.2), `reference_repos/mem0-main/`

---

## 1. Context & Identified Gap

- **PRD §5** requires long-term memory persisting user preferences, historical jurisdiction choices, and active compliance watchlists across sessions.
- **Master Project Instructions (§2 & §4)** mandate **Mem0** with **tenant-isolated long-term memory** backed by **PostgreSQL + pgvector**.
- Currently, `backend/` has no Mem0 adapter or vector storage integration.

## 2. Impact

- Returning founders or enterprise expansion teams must re-state preferences across sessions, and regulatory watchlists cannot leverage semantic recall across prior decisions.
- Storing unsegmented or unredacted memories in a shared vector index creates a severe cross-tenant data leakage risk (violating BR-5 and SRD §7.2).

## 3. Decision

1. **Define Domain `MemoryPort` (`backend/app/domain/ports.py`):**
   - Operations: `add_memory(tenant_id, user_id, workspace_id, messages, metadata)`, `search_memories(tenant_id, user_id, query, limit)`, `get_workspace_memories(tenant_id, workspace_id)`, `delete_workspace_memories(tenant_id, workspace_id)` (for GDPR/UAE PDPL right-to-erasure).
2. **Implement `Mem0MemoryAdapter` (`backend/app/infrastructure/memory/mem0_adapter.py`):**
   - Uses `mem0.AsyncMemory` (OSS backed by PostgreSQL `pgvector` collection) with explicit tenant-scoped composite identifiers:
     - `user_id = f"{tenant_id}:{user_id}"`
     - `agent_id` / `run_id` metadata filters containing `tenant_id` and `workspace_id`.
   - Every `search_memories` call enforces strict `tenant_id` metadata filtering and validates returned records belong to the calling tenant before returning to any agent.
3. **Mandatory PII Redaction Pre-Hook:**
   - Before calling Mem0 `add()`, run `pii_redactor` so passport numbers, Emirates IDs, IBANs, and raw KYC identifiers are NEVER embedded or persisted in vector memory; only operational preferences, chosen jurisdiction pathways, visa needs, and compliance alerts are stored.

## 4. Consequences

- **Positive:** Persistent cross-session founder memory, zero cross-tenant vector contamination, and compliance with UAE data privacy rules.
- **Negative:** Adds embedding latency/cost on memory writes (mitigated by running non-blocking background memory indexing after user responses stream).
