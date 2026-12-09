"""Regulatory compliance, monitoring, versioned knowledge base, alerts, and pgvector chunks."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, EmbeddingVector, TenantScopedMixin, TimestampMixin


class RegulatorySource(Base, TimestampMixin):
    """Monitored official UAE government portal / gazette endpoint."""

    __tablename__ = "regulatory_sources"

    source_key: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    authority: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    jurisdiction: Mapped[str] = mapped_column(String(64), nullable=False)
    official_url: Mapped[str] = mapped_column(String(512), nullable=False)
    last_content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_official: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    monitoring_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    applicable_activities: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    category_tags: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    trust_tier: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="official_authority",
        server_default="official_authority",
    )


class RegulatoryDocument(Base, TimestampMixin):
    """Canonical UAE regulatory document tracked in the knowledge base across versions."""

    __tablename__ = "regulatory_documents"

    source_key: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    authority: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    source_url: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    jurisdiction: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    document_type: Mapped[str] = mapped_column(
        String(64), nullable=False, default="regulation", server_default="regulation"
    )
    applicable_activities: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    current_version: Mapped[str] = mapped_column(
        String(32), nullable=False, default="1.0", server_default="1.0"
    )
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class RegulatoryDocumentVersion(Base, TimestampMixin):
    """Immutable historical snapshot of each regulatory document version."""

    __tablename__ = "regulatory_document_versions"

    document_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("regulatory_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number: Mapped[str] = mapped_column(String(32), nullable=False)
    is_current: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true"), index=True
    )
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    extracted_text: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_claims: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    last_verified_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class RegulatoryUpdate(Base, TimestampMixin):
    """Detected change published on an official UAE regulatory portal."""

    __tablename__ = "regulatory_updates"

    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("regulatory_sources.id", ondelete="CASCADE"), nullable=False
    )
    authority: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_url: Mapped[str] = mapped_column(String(512), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    change_category: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="licensing_requirement",
        server_default="licensing_requirement",
    )
    significance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="major", server_default="major"
    )
    previous_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_version: Mapped[str] = mapped_column(
        String(32), nullable=False, default="1.0", server_default="1.0"
    )
    impacted_jurisdictions: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    impacted_activities: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )


class RegulatoryAlert(Base, TenantScopedMixin):
    """Tenant- and workspace-scoped alert emitted when a regulatory update impacts setup."""

    __tablename__ = "regulatory_alerts"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    update_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("regulatory_updates.id", ondelete="SET NULL"), nullable=True
    )
    authority: Mapped[str] = mapped_column(String(120), nullable=False)
    change_summary: Mapped[str] = mapped_column(Text, nullable=False)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_url: Mapped[str] = mapped_column(String(512), nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    change_category: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="licensing_requirement",
        server_default="licensing_requirement",
    )
    significance: Mapped[str] = mapped_column(
        String(32), nullable=False, default="major", server_default="major"
    )
    review_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    review_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending_review", server_default="pending_review"
    )
    reviewed_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_notes: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    preserves_approved_payloads: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    potential_consequences: Mapped[str] = mapped_column(
        Text, nullable=False, default="", server_default=""
    )
    affected_regulations: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    preserves_prior_assessments: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )


class ComplianceRequirement(Base, TenantScopedMixin):
    """Applicable UAE compliance mandate (Corporate Tax, VAT, UBO, ESR, AML/goAML)."""

    __tablename__ = "compliance_requirements"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    authority: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ComplianceAssessment(Base, TenantScopedMixin):
    """Compliance evaluation record tying requirements to verified citations."""

    __tablename__ = "compliance_assessments"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    requirement_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("compliance_requirements.id", ondelete="CASCADE"),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    citation_urls: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    assessed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    assessment_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    domain_category: Mapped[str] = mapped_column(
        String(64), nullable=False, default="corporate_tax", server_default="corporate_tax"
    )
    details_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    official_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    is_historical_preserved: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )


class ComplianceDeadline(Base, TenantScopedMixin):
    """Tracked post-setup statutory filing deadlines (FTA VAT, CIT, UBO, Renewal)."""

    __tablename__ = "compliance_deadlines"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    requirement_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("compliance_requirements.id", ondelete="SET NULL"),
        nullable=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="upcoming")
    requirement_text: Mapped[str] = mapped_column(
        Text, nullable=False, default="", server_default=""
    )
    responsible_party: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        default="Founder / Finance Lead",
        server_default="Founder / Finance Lead",
    )
    applicable_authority: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        default="UAE Authority",
        server_default="UAE Authority",
    )
    evidence_source_url: Mapped[str] = mapped_column(
        String(512), nullable=False, default="", server_default=""
    )
    reminder_schedule: Mapped[list[int]] = mapped_column(
        JSONB,
        nullable=False,
        default=lambda: [30, 14, 7, 1],
        server_default=text("'[30, 14, 7, 1]'::jsonb"),
    )
    notify_email: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    notify_in_app: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    last_notified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class RegulatoryDocumentChunk(Base, TimestampMixin):
    """pgvector-indexed semantic chunk of an official UAE regulatory document."""

    __tablename__ = "regulatory_document_chunks"

    document_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("regulatory_document_versions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    source_authority: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    document_title: Mapped[str] = mapped_column(
        String(255), nullable=False, default="", server_default=""
    )
    jurisdiction: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    document_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    applicable_activities: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    retrieval_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0")
    is_current: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true"), index=True
    )
    official_source_url: Mapped[str] = mapped_column(String(512), nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    embedding: Mapped[list[float]] = mapped_column(
        EmbeddingVector(1536, use_pgvector=True), nullable=False
    )
