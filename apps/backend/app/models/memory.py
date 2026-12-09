"""Tenant-isolated Mem0 long-term memory tracking, permissions, consent, and audit logs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantScopedMixin


class MemoryRecordModel(Base, TenantScopedMixin):
    """Relational governance record mirroring tenant-scoped Mem0 semantic entries."""

    __tablename__ = "memory_records"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True
    )
    external_memory_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, default="user")
    content_redacted: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, default="", index=True)
    relevance_score: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    provenance_source: Mapped[str] = mapped_column(
        String(120), nullable=False, default="workflow_extraction"
    )
    consent_granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)


class MemoryPermission(Base, TenantScopedMixin):
    """Explicit read/write/delete ACLs governing memory operations per workspace."""

    __tablename__ = "memory_permissions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    workspace_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=True
    )
    can_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_write: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    can_delete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class MemoryConsentRecord(Base, TenantScopedMixin):
    """Tracks explicit user consent & retention period per memory category inside a tenant."""

    __tablename__ = "memory_consent_records"
    __table_args__ = (UniqueConstraint("tenant_id", "user_id", "category"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    retention_days: Mapped[int] = mapped_column(Integer, nullable=False, default=365)
    consent_version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0")
    granted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class OrganizationMemoryPolicy(Base, TenantScopedMixin):
    """Organization-level governance controls for long-term Mem0 memory."""

    __tablename__ = "organization_memory_policies"
    __table_args__ = (UniqueConstraint("tenant_id"),)

    memory_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_user_memory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_business_memory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_licensing_memory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_compliance_memory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    allow_banking_memory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    default_retention_days: Mapped[int] = mapped_column(Integer, nullable=False, default=365)
    require_explicit_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    auto_redact_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class MemoryAuditLog(Base, TenantScopedMixin):
    """Immutable audit trail for Mem0 memory reads, writes, and erasures."""

    __tablename__ = "memory_audit_logs"

    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    memory_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("memory_records.id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    trace_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
