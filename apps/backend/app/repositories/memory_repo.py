"""Tenant-scoped SQLAlchemy repository for Mem0 governance, consent, policies, and audit."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, NotFoundError
from app.core.logging import redact_sensitive_value
from app.core.rbac import ORG_WIDE_WORKSPACE_READ_ROLES, SystemRole
from app.core.security import compute_content_hash, is_near_duplicate
from app.models.identity import Organization, OrganizationMember, Role, User
from app.models.memory import (
    MemoryAuditLog,
    MemoryConsentRecord,
    MemoryPermission,
    MemoryRecordModel,
    OrganizationMemoryPolicy,
)
from app.models.workspace import Workspace, WorkspaceShare
from app.repositories.workspace_repo import WorkspaceRepository


class MemoryGovernanceRepository:
    """Manages consent records, org policies, retention, deduplication, and audit trails."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def assert_active_membership(self, user_id: uuid.UUID) -> str:
        """Verify caller still holds an active membership inside `tenant_id`."""
        stmt = (
            select(Role.name)
            .join(OrganizationMember, OrganizationMember.role_id == Role.id)
            .join(User, User.id == OrganizationMember.user_id)
            .join(Organization, Organization.id == OrganizationMember.organization_id)
            .where(
                OrganizationMember.tenant_id == self._tenant_id,
                OrganizationMember.organization_id == self._tenant_id,
                OrganizationMember.user_id == user_id,
                User.is_active.is_(True),
                User.tenant_id == self._tenant_id,
                Organization.status == "active",
            )
        )
        role_name = (await self._session.execute(stmt)).scalar_one_or_none()
        if role_name is None:
            raise AuthorizationError(
                "User no longer belongs to organization; long-term memory access revoked."
            )
        return str(role_name)

    async def assert_workspace_access(
        self,
        *,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID | None,
        write: bool = False,
    ) -> None:
        if workspace_id is None:
            return
        _, scope = await WorkspaceRepository(self._session, self._tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit" if write else "view",
        )
        if scope == "shared_artifacts_only":
            raise AuthorizationError("Artifact-only sharing does not authorize workspace memory.")

    async def get_or_create_org_policy(self) -> OrganizationMemoryPolicy:
        """Fetch organization memory governance policy or create defaults inside tenant RLS."""
        stmt = select(OrganizationMemoryPolicy).where(
            OrganizationMemoryPolicy.tenant_id == self._tenant_id
        )
        policy = (await self._session.execute(stmt)).scalar_one_or_none()
        if policy is not None:
            return policy
        policy = OrganizationMemoryPolicy(
            tenant_id=self._tenant_id,
            memory_enabled=True,
            default_retention_days=365,
            require_explicit_consent=True,
            auto_redact_sensitive=True,
        )
        self._session.add(policy)
        await self._session.flush()
        return policy

    async def update_org_policy(
        self,
        *,
        actor_user_id: uuid.UUID,
        updates: dict[str, Any],
    ) -> OrganizationMemoryPolicy:
        """Update organization memory governance policy and append immutable audit event."""
        policy = await self.get_or_create_org_policy()
        allowed_fields = {
            "memory_enabled",
            "allow_user_memory",
            "allow_business_memory",
            "allow_licensing_memory",
            "allow_compliance_memory",
            "allow_banking_memory",
            "default_retention_days",
            "require_explicit_consent",
            "auto_redact_sensitive",
        }
        for key, value in updates.items():
            if key in allowed_fields and value is not None:
                setattr(policy, key, value)
        await self._session.flush()
        await self.append_audit(
            actor_user_id=actor_user_id,
            action="policy_updated",
            reason=f"Updated organization memory policy ({', '.join(updates.keys())})",
        )
        return policy

    async def set_user_consent(
        self,
        *,
        user_id: uuid.UUID,
        category: str,
        granted: bool,
        retention_days: int = 365,
        consent_version: str = "1.0",
    ) -> MemoryConsentRecord:
        """Record or revoke explicit user consent for retaining a memory category."""
        now = datetime.now(UTC)
        stmt = select(MemoryConsentRecord).where(
            MemoryConsentRecord.tenant_id == self._tenant_id,
            MemoryConsentRecord.user_id == user_id,
            MemoryConsentRecord.category == category,
        )
        rec = (await self._session.execute(stmt)).scalar_one_or_none()
        if rec is None:
            rec = MemoryConsentRecord(
                tenant_id=self._tenant_id,
                user_id=user_id,
                category=category,
                granted=granted,
                retention_days=retention_days,
                consent_version=consent_version,
                granted_at=now if granted else None,
                revoked_at=None if granted else now,
            )
            self._session.add(rec)
        else:
            rec.granted = granted
            rec.retention_days = retention_days
            rec.consent_version = consent_version
            if granted:
                rec.granted_at = now
                rec.revoked_at = None
            else:
                rec.revoked_at = now
        await self._session.flush()
        await self.append_audit(
            actor_user_id=user_id,
            action="consent_granted" if granted else "consent_revoked",
            reason=f"Category '{category}' consent set to {granted} (retention={retention_days}d)",
        )
        return rec

    async def list_user_consents(self, *, user_id: uuid.UUID) -> Sequence[MemoryConsentRecord]:
        """List explicit category consent records for a user inside tenant."""
        stmt = (
            select(MemoryConsentRecord)
            .where(
                MemoryConsentRecord.tenant_id == self._tenant_id,
                MemoryConsentRecord.user_id == user_id,
            )
            .order_by(MemoryConsentRecord.category.asc())
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def check_write_allowed(
        self, *, user_id: uuid.UUID, category: str
    ) -> tuple[bool, int, str | None]:
        """Verify org policy & explicit user consent before persisting a category memory."""
        policy = await self.get_or_create_org_policy()
        if not policy.memory_enabled:
            return False, policy.default_retention_days, "Memory disabled by organization policy."

        category_flag = f"allow_{category}_memory"
        if hasattr(policy, category_flag) and not bool(getattr(policy, category_flag)):
            return False, policy.default_retention_days, f"Category '{category}' disabled by org."

        stmt = select(MemoryConsentRecord).where(
            MemoryConsentRecord.tenant_id == self._tenant_id,
            MemoryConsentRecord.user_id == user_id,
            MemoryConsentRecord.category == category,
        )
        consent = (await self._session.execute(stmt)).scalar_one_or_none()
        if consent is not None:
            if not consent.granted:
                return False, consent.retention_days, f"User revoked consent for '{category}'."
            return True, consent.retention_days, None

        if policy.require_explicit_consent:
            return (
                False,
                policy.default_retention_days,
                (f"Explicit user consent required before saving '{category}' memory."),
            )
        return True, policy.default_retention_days, None

    async def ensure_user_permission(
        self, *, user_id: uuid.UUID, workspace_id: uuid.UUID | None
    ) -> MemoryPermission:
        """Ensure ACL row exists for user/workspace."""
        cond = [
            MemoryPermission.tenant_id == self._tenant_id,
            MemoryPermission.user_id == user_id,
            (
                MemoryPermission.workspace_id.is_(None)
                if workspace_id is None
                else MemoryPermission.workspace_id == workspace_id
            ),
        ]
        perm = (
            await self._session.execute(select(MemoryPermission).where(and_(*cond)))
        ).scalar_one_or_none()
        if perm is not None:
            return perm
        perm = MemoryPermission(
            tenant_id=self._tenant_id,
            user_id=user_id,
            workspace_id=workspace_id,
            can_read=True,
            can_write=True,
            can_delete=True,
        )
        self._session.add(perm)
        await self._session.flush()
        return perm

    async def find_duplicate_record(
        self,
        *,
        user_id: uuid.UUID,
        workspace_id: uuid.UUID | None,
        category: str,
        content: str,
    ) -> MemoryRecordModel | None:
        """Locate existing active memory with identical hash or near-duplicate phrasing."""
        now = datetime.now(UTC)
        c_hash = compute_content_hash(content)
        stmt = select(MemoryRecordModel).where(
            MemoryRecordModel.tenant_id == self._tenant_id,
            MemoryRecordModel.user_id == user_id,
            MemoryRecordModel.category == category,
            MemoryRecordModel.deleted_at.is_(None),
            or_(MemoryRecordModel.expires_at.is_(None), MemoryRecordModel.expires_at > now),
        )
        if workspace_id is not None:
            stmt = stmt.where(MemoryRecordModel.workspace_id == workspace_id)

        rows = (await self._session.execute(stmt)).scalars().all()
        for row in rows:
            if row.content_hash == c_hash or is_near_duplicate(content, row.content_redacted):
                return row
        return None

    async def upsert_memory_record(
        self,
        *,
        user_id: uuid.UUID,
        workspace_id: uuid.UUID | None,
        external_memory_id: str,
        category: str,
        content_redacted: str,
        relevance_score: float,
        provenance_source: str,
        retention_days: int,
        metadata: dict[str, Any] | None = None,
        trace_id: str | None = None,
    ) -> tuple[MemoryRecordModel, bool]:
        """Insert or refresh deduplicated memory entry and append immutable audit log."""
        await self.ensure_user_permission(user_id=user_id, workspace_id=workspace_id)
        now = datetime.now(UTC)
        expires_at = now + timedelta(days=retention_days)

        existing = await self.find_duplicate_record(
            user_id=user_id,
            workspace_id=workspace_id,
            category=category,
            content=content_redacted,
        )
        if existing is not None:
            existing.relevance_score = max(existing.relevance_score, relevance_score)
            existing.expires_at = expires_at
            existing.provenance_source = provenance_source
            merged = dict(existing.metadata_json or {})
            merged.update(redact_sensitive_value(metadata or {}))
            merged["last_confirmed_at"] = now.isoformat()
            existing.metadata_json = merged
            await self._session.flush()
            await self.append_audit(
                actor_user_id=user_id,
                memory_record_id=existing.id,
                action="deduplicated_refresh",
                reason=f"Refreshed existing {category} memory without duplicate storage",
                trace_id=trace_id,
            )
            return existing, True

        rec = MemoryRecordModel(
            tenant_id=self._tenant_id,
            user_id=user_id,
            workspace_id=workspace_id,
            external_memory_id=external_memory_id,
            category=category,
            content_redacted=content_redacted,
            content_hash=compute_content_hash(content_redacted),
            relevance_score=relevance_score,
            provenance_source=provenance_source,
            consent_granted=True,
            expires_at=expires_at,
            metadata_json=redact_sensitive_value(metadata or {}),
        )
        self._session.add(rec)
        await self._session.flush()
        await self.append_audit(
            actor_user_id=user_id,
            memory_record_id=rec.id,
            action="write",
            reason=f"Stored {category} memory (retention={retention_days}d)",
            trace_id=trace_id,
        )
        return rec, False

    async def search_active_records(
        self,
        *,
        user_id: uuid.UUID,
        role_name: str,
        query: str = "",
        workspace_id: uuid.UUID | None = None,
        category: str | None = None,
        limit: int = 10,
    ) -> Sequence[MemoryRecordModel]:
        """Search non-expired, non-deleted memories inside tenant RLS scope and audit access."""
        now = datetime.now(UTC)
        stmt = select(MemoryRecordModel).where(
            MemoryRecordModel.tenant_id == self._tenant_id,
            MemoryRecordModel.deleted_at.is_(None),
            or_(MemoryRecordModel.expires_at.is_(None), MemoryRecordModel.expires_at > now),
        )
        if role_name not in {SystemRole.PLATFORM_ADMIN.value, SystemRole.ORGANIZATION_ADMIN.value}:
            stmt = stmt.where(MemoryRecordModel.user_id == user_id)
        if workspace_id is not None:
            stmt = stmt.where(
                or_(
                    MemoryRecordModel.workspace_id == workspace_id,
                    MemoryRecordModel.workspace_id.is_(None),
                )
            )
        shared = select(WorkspaceShare.workspace_id).where(
            WorkspaceShare.tenant_id == self._tenant_id,
            WorkspaceShare.shared_with_user_id == user_id,
            WorkspaceShare.artifact_id.is_(None),
            or_(WorkspaceShare.expires_at.is_(None), WorkspaceShare.expires_at > now),
        )
        accessible = select(Workspace.id).where(Workspace.tenant_id == self._tenant_id)
        if role_name not in ORG_WIDE_WORKSPACE_READ_ROLES:
            accessible = accessible.where(
                or_(Workspace.owner_user_id == user_id, Workspace.id.in_(shared))
            )
        stmt = stmt.where(
            or_(
                MemoryRecordModel.workspace_id.is_(None),
                MemoryRecordModel.workspace_id.in_(accessible),
            )
        )
        if category is not None:
            stmt = stmt.where(MemoryRecordModel.category == category)

        stmt = stmt.order_by(
            MemoryRecordModel.relevance_score.desc(),
            MemoryRecordModel.updated_at.desc(),
        )
        rows = (await self._session.execute(stmt)).scalars().all()

        terms = [t.lower() for t in query.split() if len(t) > 1]
        if terms:
            ranked: list[tuple[int, MemoryRecordModel]] = []
            for row in rows:
                hay = f"{row.content_redacted} {row.category}".lower()
                score = sum(1 for t in terms if t in hay)
                if score > 0:
                    ranked.append((score, row))
            ranked.sort(key=lambda item: (item[0], item[1].relevance_score), reverse=True)
            selected = [r for _, r in ranked[:limit]]
        else:
            selected = list(rows[:limit])

        await self.append_audit(
            actor_user_id=user_id,
            action="read_search",
            reason=f"Searched memories (category={category or 'all'}, hits={len(selected)})",
        )
        return selected

    async def update_memory_record(
        self,
        *,
        user_id: uuid.UUID,
        role_name: str,
        memory_id: uuid.UUID,
        content_redacted: str,
        relevance_score: float,
        metadata: dict[str, Any] | None = None,
    ) -> MemoryRecordModel:
        """Update an active memory record owned by caller or org admin."""
        stmt = select(MemoryRecordModel).where(
            MemoryRecordModel.tenant_id == self._tenant_id,
            MemoryRecordModel.id == memory_id,
            MemoryRecordModel.deleted_at.is_(None),
        )
        rec = (await self._session.execute(stmt)).scalar_one_or_none()
        if rec is None:
            raise NotFoundError("Memory record not found inside organization.")
        if rec.user_id != user_id and role_name not in {
            SystemRole.PLATFORM_ADMIN.value,
            SystemRole.ORGANIZATION_ADMIN.value,
        }:
            raise AuthorizationError("Cannot modify another user's memory record.")

        await self.assert_workspace_access(
            user_id=user_id, role_name=role_name, workspace_id=rec.workspace_id, write=True
        )
        rec.content_redacted = content_redacted
        rec.content_hash = compute_content_hash(content_redacted)
        rec.relevance_score = relevance_score
        if metadata:
            merged = dict(rec.metadata_json or {})
            merged.update(redact_sensitive_value(metadata))
            rec.metadata_json = merged
        await self._session.flush()
        await self.append_audit(
            actor_user_id=user_id,
            memory_record_id=rec.id,
            action="update",
            reason=f"Updated {rec.category} memory content",
        )
        return rec

    async def soft_delete_memory_record(
        self,
        *,
        user_id: uuid.UUID,
        role_name: str,
        memory_id: uuid.UUID,
        reason: str = "user_requested_deletion",
    ) -> str:
        """Mark a memory record deleted and return external_memory_id for Mem0 deletion."""
        stmt = select(MemoryRecordModel).where(
            MemoryRecordModel.tenant_id == self._tenant_id,
            MemoryRecordModel.id == memory_id,
            MemoryRecordModel.deleted_at.is_(None),
        )
        rec = (await self._session.execute(stmt)).scalar_one_or_none()
        if rec is None:
            raise NotFoundError("Memory record not found.")
        if rec.user_id != user_id and role_name not in {
            SystemRole.PLATFORM_ADMIN.value,
            SystemRole.ORGANIZATION_ADMIN.value,
        }:
            raise AuthorizationError("Cannot delete another user's memory record.")

        await self.assert_workspace_access(
            user_id=user_id, role_name=role_name, workspace_id=rec.workspace_id, write=True
        )
        rec.deleted_at = datetime.now(UTC)
        await self._session.flush()
        await self.append_audit(
            actor_user_id=user_id,
            memory_record_id=rec.id,
            action="delete",
            reason=reason,
        )
        return rec.external_memory_id

    async def soft_delete_all_user_memories(
        self,
        *,
        user_id: uuid.UUID,
        actor_user_id: uuid.UUID,
        reason: str = "user_erasure_request",
    ) -> list[str]:
        """Erase all active memories belonging to `user_id` inside `tenant_id`."""
        stmt = select(MemoryRecordModel).where(
            MemoryRecordModel.tenant_id == self._tenant_id,
            MemoryRecordModel.user_id == user_id,
            MemoryRecordModel.deleted_at.is_(None),
        )
        rows = (await self._session.execute(stmt)).scalars().all()
        now = datetime.now(UTC)
        ext_ids: list[str] = []
        for row in rows:
            row.deleted_at = now
            ext_ids.append(row.external_memory_id)
        await self._session.flush()
        await self.append_audit(
            actor_user_id=actor_user_id,
            action="delete_all_user_memories",
            reason=f"{reason} (count={len(ext_ids)})",
        )
        return ext_ids

    async def purge_expired_memories(self, *, actor_user_id: uuid.UUID | None = None) -> int:
        """Expire retention-lapsed memories and audit purge."""
        now = datetime.now(UTC)
        stmt = select(MemoryRecordModel).where(
            MemoryRecordModel.tenant_id == self._tenant_id,
            MemoryRecordModel.deleted_at.is_(None),
            MemoryRecordModel.expires_at.is_not(None),
            MemoryRecordModel.expires_at <= now,
        )
        expired = (await self._session.execute(stmt)).scalars().all()
        for row in expired:
            row.deleted_at = now
        await self._session.flush()
        if expired:
            await self.append_audit(
                actor_user_id=actor_user_id,
                action="purge_expired",
                reason=f"Expired {len(expired)} retention-lapsed memories",
            )
        return len(expired)

    async def list_audit_logs(self, *, limit: int = 50) -> Sequence[MemoryAuditLog]:
        """List immutable memory audit logs inside active tenant."""
        stmt = (
            select(MemoryAuditLog)
            .where(MemoryAuditLog.tenant_id == self._tenant_id)
            .order_by(MemoryAuditLog.created_at.desc())
            .limit(min(max(limit, 1), 200))
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def append_audit(
        self,
        *,
        actor_user_id: uuid.UUID | None,
        action: str,
        reason: str,
        memory_record_id: uuid.UUID | None = None,
        trace_id: str | None = None,
    ) -> MemoryAuditLog:
        """Append immutable audit trail entry for any memory lifecycle event."""
        entry = MemoryAuditLog(
            tenant_id=self._tenant_id,
            actor_user_id=actor_user_id,
            memory_record_id=memory_record_id,
            action=action,
            reason=str(redact_sensitive_value(reason))[:255],
            trace_id=trace_id,
        )
        self._session.add(entry)
        await self._session.flush()
        return entry
