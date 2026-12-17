"""Production Mem0 service with strict tenant isolation, lifecycle, PII filter, and fallback."""

from __future__ import annotations

import importlib
import os
import sys
import threading
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from app.core.config import Settings
from app.core.exceptions import ValidationError
from app.core.logging import get_logger
from app.database.session import DatabaseManager
from app.memory.port import (
    MemoryContextBundle,
    MemoryPort,
    MemoryRecord,
    MemorySearchResult,
)
from app.memory.privacy import (
    MemoryCategory,
    classify_memory_category,
    sanitize_and_screen_memory,
)
from app.models.memory import MemoryRecordModel
from app.repositories.memory_repo import MemoryGovernanceRepository

logger = get_logger("biznavigator.memory.mem0")
_mem0_import_lock = threading.Lock()


def _load_mem0_module(settings: Settings) -> Any:
    """Select supported SDK state storage before its first, side-effecting import."""
    with _mem0_import_lock:
        directory = Path(
            os.environ.get("MEM0_DIR")
            or Path(settings.MEM0_HISTORY_DB_PATH).resolve().parent / ".mem0"
        ).resolve()
        loaded = sys.modules.get("mem0.memory.setup")
        if loaded is not None and Path(loaded.mem0_dir).resolve() != directory:
            raise RuntimeError("Mem0 SDK state directory was already initialized differently")
        os.environ["MEM0_DIR"] = str(directory)
        # SDK usage analytics are separate from application Langfuse observability.
        os.environ.setdefault("MEM0_TELEMETRY", "false")
        return importlib.import_module("mem0")


def build_mem0_oss_config(settings: Settings) -> dict[str, Any]:
    """Build Mem0 OSS PGVector configuration dictionary isolated from workflow checkpoints."""
    dsn = settings.psycopg_dsn
    openai_key = settings.OPENAI_API_KEY.get_secret_value().strip()
    return {
        "version": "v1.1",
        "history_db_path": settings.MEM0_HISTORY_DB_PATH,
        "vector_store": {
            "provider": "pgvector",
            "config": {
                "collection_name": settings.MEM0_COLLECTION_NAME,
                "embedding_model_dims": settings.PGVECTOR_DIMENSIONS,
                "connection_string": dsn,
                "hnsw": True,
            },
        },
        **(
            {
                "llm": {
                    "provider": "openai",
                    "config": {
                        "api_key": openai_key,
                        "model": "gpt-4o-mini",
                    },
                },
                "embedder": {
                    "provider": "openai",
                    "config": {
                        "api_key": openai_key,
                        "model": "text-embedding-3-small",
                        "embedding_dims": settings.PGVECTOR_DIMENSIONS,
                    },
                },
            }
            if openai_key
            else {}
        ),
    }


def _to_memory_record(row: MemoryRecordModel) -> MemoryRecord:
    cat = (
        MemoryCategory(row.category)
        if row.category in MemoryCategory._value2member_map_
        else MemoryCategory.BUSINESS
    )
    return MemoryRecord(
        memory_id=str(row.id),
        tenant_id=str(row.tenant_id),
        user_id=str(row.user_id),
        workspace_id=str(row.workspace_id) if row.workspace_id else None,
        category=cat,
        content=row.content_redacted,
        relevance_score=row.relevance_score,
        provenance_source=row.provenance_source,
        consent_granted=row.consent_granted,
        expires_at=row.expires_at,
        created_at=row.created_at,
        updated_at=row.updated_at,
        metadata={
            **dict(row.metadata_json or {}),
            "external_memory_id": row.external_memory_id,
        },
    )


class Mem0MemoryService(MemoryPort):
    """Tenant-isolated Mem0 adapter paired with PostgreSQL RLS governance & graceful fallback."""

    def __init__(
        self,
        *,
        settings: Settings,
        database: DatabaseManager,
        mem0_client: Any | None = None,
    ) -> None:
        self._settings = settings
        self._db = database
        self._mem0_client = mem0_client
        self._degraded = False
        self._initialized_default = mem0_client is not None

    @property
    def is_degraded(self) -> bool:
        """Return True when external Mem0 vector client failed and SQL fallback is active."""
        return self._degraded

    @staticmethod
    def scoped_user_key(*, organization_id: str, user_id: str) -> str:
        """Composite Mem0 user identifier isolating identically formatted IDs across tenants."""
        return f"{organization_id}:{user_id}"

    async def _get_mem0_client(self) -> Any | None:
        """Lazily resolve configured Mem0 AsyncMemory/AsyncMemoryClient, failing softly."""
        if not self._settings.MEM0_ENABLED or self._settings.MEM0_PROVIDER == "local_fallback":
            return None
        if self._mem0_client is not None:
            return self._mem0_client
        if self._initialized_default:
            return None

        self._initialized_default = True
        try:
            platform_key = self._settings.MEM0_API_KEY.get_secret_value().strip()
            if self._settings.MEM0_PROVIDER == "platform":
                if not platform_key:
                    self._degraded = True
                    logger.warning("mem0_platform_credentials_missing_degraded")
                    return None
                module = _load_mem0_module(self._settings)
                self._mem0_client = module.AsyncMemoryClient(api_key=platform_key)
                return self._mem0_client

            if self._settings.OPENAI_API_KEY.get_secret_value().strip():
                module = _load_mem0_module(self._settings)
                cfg = build_mem0_oss_config(self._settings)
                self._mem0_client = await module.AsyncMemory.from_config(cfg)
                return self._mem0_client
            self._degraded = True
            logger.warning("mem0_oss_credentials_missing_degraded")
        except Exception as exc:
            self._degraded = True
            logger.warning("mem0_client_unavailable_degraded", error=type(exc).__name__)
        return None

    async def add_memory(
        self,
        *,
        tenant_id: str,
        user_id: str,
        workspace_id: str | None,
        messages: list[dict[str, str]],
        category: MemoryCategory | None = None,
        metadata: dict[str, Any] | None = None,
        provenance_source: str = "workflow_extraction",
        retention_days: int | None = None,
        reject_sensitive: bool = True,
        min_relevance: float = 0.35,
    ) -> list[MemoryRecord]:
        """Classify, screen PII, deduplicate, enforce consent/policy, and index memory."""
        raw_text = "\n".join(
            str(m.get("content", "")).strip() for m in messages if m.get("content")
        )
        if not raw_text.strip():
            return []

        screened = sanitize_and_screen_memory(
            raw_text,
            reject_sensitive=reject_sensitive,
            min_relevance=min_relevance,
        )
        if not screened.should_persist:
            if screened.had_sensitive_data and reject_sensitive:
                raise ValidationError(
                    screened.rejection_reason
                    or "Sensitive personal/KYC/financial data excluded from semantic memory."
                )
            return []

        resolved_category = classify_memory_category(screened.sanitized_content, category)
        org_uuid = uuid.UUID(tenant_id)
        user_uuid = uuid.UUID(user_id)
        ws_uuid = uuid.UUID(workspace_id) if workspace_id else None

        async with self._db.tenant_session(org_uuid) as sess:
            repo = MemoryGovernanceRepository(sess, org_uuid)
            role_name = await repo.assert_active_membership(user_uuid)
            await repo.assert_workspace_access(
                user_id=user_uuid, role_name=role_name, workspace_id=ws_uuid, write=True
            )
            allowed, policy_retention, reason = await repo.check_write_allowed(
                user_id=user_uuid,
                category=resolved_category.value,
            )
            if not allowed:
                await repo.append_audit(
                    actor_user_id=user_uuid,
                    action="write_blocked_governance",
                    reason=reason or "Policy/consent denied memory write",
                )
                return []

            eff_retention = retention_days or policy_retention
            duplicate = await repo.find_duplicate_record(
                user_id=user_uuid,
                workspace_id=ws_uuid,
                category=resolved_category.value,
                content=screened.sanitized_content,
            )
            external_id = (
                duplicate.external_memory_id if duplicate else f"mem0_{uuid.uuid4().hex[:16]}"
            )

            # Call Mem0 vector backend only for net-new facts (degrade gracefully on outage)
            if duplicate is None:
                client = await self._get_mem0_client()
                if client is not None:
                    try:
                        exp_date = (
                            (datetime.now(UTC) + timedelta(days=eff_retention)).date().isoformat()
                        )
                        mem_meta = {
                            **dict(metadata or {}),
                            "organization_id": tenant_id,
                            "user_id": user_id,
                            "workspace_id": workspace_id or "",
                            "category": resolved_category.value,
                            "provenance_source": provenance_source,
                        }
                        res = await client.add(
                            [{"role": "user", "content": screened.sanitized_content}],
                            user_id=self.scoped_user_key(
                                organization_id=tenant_id, user_id=user_id
                            ),
                            agent_id=resolved_category.value,
                            run_id=workspace_id or "org",
                            metadata=mem_meta,
                            expiration_date=exp_date,
                            infer=False,
                        )
                        results = res.get("results", []) if isinstance(res, dict) else []
                        if results and isinstance(results[0], dict) and results[0].get("id"):
                            external_id = str(results[0]["id"])
                    except Exception as exc:
                        self._degraded = True
                        logger.warning(
                            "mem0_add_failed_using_sql_fallback",
                            tenant_id=tenant_id,
                            error=type(exc).__name__,
                        )

            rec, _ = await repo.upsert_memory_record(
                user_id=user_uuid,
                workspace_id=ws_uuid,
                external_memory_id=external_id,
                category=resolved_category.value,
                content_redacted=screened.sanitized_content,
                relevance_score=screened.relevance_score,
                provenance_source=provenance_source,
                retention_days=eff_retention,
                metadata={
                    **dict(metadata or {}),
                    "organization_id": tenant_id,
                    "degraded_mode": self._degraded,
                },
            )
            return [_to_memory_record(rec)]

    async def search_memories_with_status(
        self,
        *,
        tenant_id: str,
        user_id: str,
        query: str,
        workspace_id: str | None = None,
        category: MemoryCategory | None = None,
        limit: int = 10,
    ) -> MemorySearchResult:
        """Query Mem0 + SQL governance layer enforcing strict tenant, expiry & membership bounds."""
        org_uuid = uuid.UUID(tenant_id)
        user_uuid = uuid.UUID(user_id)
        ws_uuid = uuid.UUID(workspace_id) if workspace_id else None

        async with self._db.tenant_session(org_uuid) as sess:
            repo = MemoryGovernanceRepository(sess, org_uuid)
            role_name = await repo.assert_active_membership(user_uuid)
            await repo.assert_workspace_access(
                user_id=user_uuid, role_name=role_name, workspace_id=ws_uuid
            )
            policy = await repo.get_or_create_org_policy()
            if not policy.memory_enabled:
                return MemorySearchResult(records=[], backend_used="policy_disabled")

            expired_purged = await repo.purge_expired_memories(actor_user_id=user_uuid)
            sql_rows = await repo.search_active_records(
                user_id=user_uuid,
                role_name=role_name,
                query=query,
                workspace_id=ws_uuid,
                category=category.value if category else None,
                limit=limit,
            )
            sql_records = [_to_memory_record(row) for row in sql_rows]

        client = await self._get_mem0_client()
        backend_used = "postgresql_fallback"
        if client is not None and query.strip():
            try:
                filters: dict[str, Any] = {
                    "user_id": self.scoped_user_key(organization_id=tenant_id, user_id=user_id),
                    "organization_id": tenant_id,
                }
                if category is not None:
                    filters["category"] = category.value
                raw_resp = await client.search(
                    query,
                    top_k=limit,
                    filters=filters,
                    threshold=self._settings.MEM0_SIMILARITY_THRESHOLD,
                )
                hits = raw_resp.get("results", []) if isinstance(raw_resp, dict) else []
                # Defense-in-depth: strictly validate organization_id on every returned Mem0 hit
                allowed_ext_ids = {
                    str(r.metadata.get("external_memory_id"))
                    for r in sql_records
                    if r.metadata.get("external_memory_id")
                }
                verified_hits: list[MemoryRecord] = []
                for h in hits:
                    if not isinstance(h, dict):
                        continue
                    meta = dict(h.get("metadata") or {})
                    if meta.get("organization_id") != tenant_id:
                        continue
                    ext_id = str(h.get("id", ""))
                    if allowed_ext_ids and ext_id not in allowed_ext_ids:
                        continue
                    matched_sql = next(
                        (r for r in sql_records if r.metadata.get("external_memory_id") == ext_id),
                        None,
                    )
                    if matched_sql is not None:
                        verified_hits.append(matched_sql)
                if verified_hits:
                    sql_records = verified_hits[:limit]
                backend_used = "mem0"
            except Exception as exc:
                self._degraded = True
                logger.warning("mem0_search_failed_using_sql_fallback", error=type(exc).__name__)
        elif client is None and not self._degraded:
            backend_used = "local_governance_store"

        return MemorySearchResult(
            records=sql_records,
            degraded_mode=self._degraded,
            backend_used=backend_used,
            filtered_expired_count=expired_purged,
        )

    async def search_memories(
        self,
        *,
        tenant_id: str,
        user_id: str,
        query: str,
        workspace_id: str | None = None,
        category: MemoryCategory | None = None,
        limit: int = 5,
    ) -> list[MemoryRecord]:
        """Search active semantic memories strictly isolated to `tenant_id`."""
        res = await self.search_memories_with_status(
            tenant_id=tenant_id,
            user_id=user_id,
            query=query,
            workspace_id=workspace_id,
            category=category,
            limit=limit,
        )
        return res.records

    async def update_memory(
        self,
        *,
        tenant_id: str,
        user_id: str,
        memory_id: str,
        new_content: str,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecord:
        """Update an existing tenant memory after strict PII screening."""
        screened = sanitize_and_screen_memory(new_content, reject_sensitive=True, min_relevance=0.2)
        if not screened.should_persist:
            raise ValidationError(screened.rejection_reason or "Rejected invalid memory update.")

        org_uuid = uuid.UUID(tenant_id)
        user_uuid = uuid.UUID(user_id)
        mem_uuid = uuid.UUID(memory_id)

        async with self._db.tenant_session(org_uuid) as sess:
            repo = MemoryGovernanceRepository(sess, org_uuid)
            role_name = await repo.assert_active_membership(user_uuid)
            updated = await repo.update_memory_record(
                user_id=user_uuid,
                role_name=role_name,
                memory_id=mem_uuid,
                content_redacted=screened.sanitized_content,
                relevance_score=screened.relevance_score,
                metadata=metadata,
            )
            ext_id = updated.external_memory_id
            record = _to_memory_record(updated)

        client = await self._get_mem0_client()
        if client is not None and ext_id:
            try:
                await client.update(ext_id, data=screened.sanitized_content, metadata=metadata)
            except Exception as exc:
                self._degraded = True
                logger.warning("mem0_update_failed_sql_updated", error=type(exc).__name__)
        return record

    async def delete_memory(
        self,
        *,
        tenant_id: str,
        user_id: str,
        memory_id: str,
        reason: str = "user_requested_deletion",
    ) -> bool:
        """Delete a single tenant-owned memory cleanly across SQL & Mem0."""
        org_uuid = uuid.UUID(tenant_id)
        user_uuid = uuid.UUID(user_id)
        mem_uuid = uuid.UUID(memory_id)

        async with self._db.tenant_session(org_uuid) as sess:
            repo = MemoryGovernanceRepository(sess, org_uuid)
            role_name = await repo.assert_active_membership(user_uuid)
            ext_id = await repo.soft_delete_memory_record(
                user_id=user_uuid,
                role_name=role_name,
                memory_id=mem_uuid,
                reason=reason,
            )

        client = await self._get_mem0_client()
        if client is not None and ext_id:
            try:
                await client.delete(ext_id)
            except Exception as exc:
                self._degraded = True
                logger.warning("mem0_delete_failed_sql_deleted", error=type(exc).__name__)
        return True

    async def delete_user_memories(
        self,
        *,
        tenant_id: str,
        user_id: str,
        actor_user_id: str | None = None,
        reason: str = "user_erasure_request",
    ) -> int:
        """Erase all active memories belonging to `user_id` inside `tenant_id`."""
        org_uuid = uuid.UUID(tenant_id)
        user_uuid = uuid.UUID(user_id)
        actor_uuid = uuid.UUID(actor_user_id) if actor_user_id else user_uuid

        async with self._db.tenant_session(org_uuid) as sess:
            repo = MemoryGovernanceRepository(sess, org_uuid)
            ext_ids = await repo.soft_delete_all_user_memories(
                user_id=user_uuid,
                actor_user_id=actor_uuid,
                reason=reason,
            )

        client = await self._get_mem0_client()
        if client is not None:
            for ext_id in ext_ids:
                try:
                    await client.delete(ext_id)
                except Exception as exc:
                    self._degraded = True
                    logger.warning(
                        "mem0_bulk_delete_item_failed", ext_id=ext_id, error=type(exc).__name__
                    )
        return len(ext_ids)

    async def retrieve_workspace_context(
        self,
        *,
        tenant_id: str,
        user_id: str,
        workspace_id: str | None = None,
    ) -> MemoryContextBundle:
        """Pre-execution hook fetching categorized cross-session memories + confirmation prompts."""
        res = await self.search_memories_with_status(
            tenant_id=tenant_id,
            user_id=user_id,
            query="",
            workspace_id=workspace_id,
            limit=40,
        )
        bundle = MemoryContextBundle(degraded_mode=res.degraded_mode)
        for rec in res.records:
            if rec.category == MemoryCategory.USER:
                bundle.user_memories.append(rec)
            elif rec.category == MemoryCategory.BUSINESS:
                bundle.business_memories.append(rec)
            elif rec.category == MemoryCategory.LICENSING:
                bundle.licensing_memories.append(rec)
            elif rec.category == MemoryCategory.COMPLIANCE:
                bundle.compliance_memories.append(rec)
            elif rec.category == MemoryCategory.BANKING:
                bundle.banking_memories.append(rec)

        for rec in (
            bundle.business_memories[:2]
            + bundle.licensing_memories[:2]
            + bundle.banking_memories[:1]
        ):
            bundle.confirmation_prompts.append(
                f"Confirm prior {rec.category.value} context still applies: '{rec.content}'"
            )
        return bundle

    async def extract_and_persist_workflow_memories(
        self,
        *,
        tenant_id: str,
        user_id: str,
        workspace_id: str | None,
        workflow_state: dict[str, Any],
    ) -> list[MemoryRecord]:
        """Post-execution hook extracting vetted cross-session facts per category."""
        saved: list[MemoryRecord] = []
        profile = workflow_state.get("startup_profile") or {}
        rec = workflow_state.get("licensing_recommendation") or {}
        gate1 = workflow_state.get("hitl_gate_1") or {}
        bank = workflow_state.get("banking_readiness") or {}
        reg = workflow_state.get("regulatory_research") or {}

        candidates: list[tuple[MemoryCategory, str]] = []
        if profile:
            candidates.append(
                (
                    MemoryCategory.BUSINESS,
                    (
                        f"Company '{profile.get('company_name')}' operates in "
                        f"'{profile.get('industry_sector')}' ({profile.get('revenue_model')}), "
                        f"uae_local_trade={profile.get('uae_local_trade')}, "
                        f"visas={profile.get('visa_quota_needed')}, "
                        f"office={profile.get('office_preference')}."
                    ),
                )
            )
        if rec:
            sel_auth = gate1.get("selected_authority") or rec.get("recommended_authority")
            sel_path = gate1.get("selected_pathway") or rec.get("recommended_pathway")
            candidates.append(
                (
                    MemoryCategory.LICENSING,
                    (
                        f"Evaluated licensing pathway {sel_path} via {sel_auth}; "
                        f"rationale: {rec.get('rationale', '')}"
                    ),
                )
            )
        if reg and reg.get("special_approvals_required"):
            candidates.append(
                (
                    MemoryCategory.COMPLIANCE,
                    (
                        f"Applicable compliance notes: {', '.join(reg['special_approvals_required'])}. "
                        f"{reg.get('corporate_tax_summary', '')}"
                    ),
                )
            )
        if bank and bank.get("recommended_banks"):
            candidates.append(
                (
                    MemoryCategory.BANKING,
                    (
                        f"Preferred banking options: {', '.join(bank['recommended_banks'][:3])}; "
                        f"readiness_score={bank.get('readiness_score', 0)}."
                    ),
                )
            )

        for cat, text in candidates:
            try:
                added = await self.add_memory(
                    tenant_id=tenant_id,
                    user_id=user_id,
                    workspace_id=workspace_id,
                    messages=[{"role": "assistant", "content": text}],
                    category=cat,
                    provenance_source="workflow_post_execution",
                    metadata={"workflow_id": str(workflow_state.get("workflow_id", ""))},
                )
                saved.extend(added)
            except Exception as exc:
                logger.warning(
                    "mem0_post_extract_skipped", category=cat.value, error=type(exc).__name__
                )
        return saved
