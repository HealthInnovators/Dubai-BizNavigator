"""Document storage metadata, generated artifacts, registration payloads, and business plans."""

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
    Numeric,
    String,
    Text,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantScopedMixin


class Document(Base, TenantScopedMixin):
    """S3-backed document metadata with checksum, AES-256 encryption tracking, and retention."""

    __tablename__ = "documents"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    uploaded_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[str] = mapped_column(String(128), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    s3_bucket: Mapped[str] = mapped_column(String(128), nullable=False)
    s3_object_key: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)
    encryption_alg: Mapped[str] = mapped_column(String(32), nullable=False, default="AES256")
    is_sensitive_kyc: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    retention_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    classification: Mapped[str | None] = mapped_column(String(64), nullable=True)
    extraction_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="pending", server_default="pending"
    )
    extraction_confidence: Mapped[float] = mapped_column(
        Float, nullable=False, default=0.0, server_default="0.0"
    )
    extracted_metadata_redacted: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    human_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    verified_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class GeneratedArtifact(Base, TenantScopedMixin):
    """Tracks VFS artifacts persisted cleanly to S3 and PostgreSQL."""

    __tablename__ = "generated_artifacts"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    vfs_path: Mapped[str] = mapped_column(String(255), nullable=False)
    artifact_type: Mapped[str] = mapped_column(String(64), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    sha256_checksum: Mapped[str] = mapped_column(String(64), nullable=False)


class RegistrationPayload(Base, TenantScopedMixin):
    """Validated company registration payload gated by explicit HITL approval."""

    __tablename__ = "registration_payloads"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    target_authority: Mapped[str] = mapped_column(String(100), nullable=False)
    licence_category: Mapped[str] = mapped_column(String(64), nullable=False)
    licence_track: Mapped[str] = mapped_column(String(64), nullable=False, default="Normal")
    trade_name_candidates: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    activity_codes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    shareholding_structure: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list
    )
    moa_inputs: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    hitl_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ubo_declarations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    initial_approval_payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    generated_forms_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    missing_fields_json: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    supporting_document_ids: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    submission_mode: Mapped[str] = mapped_column(
        String(48),
        nullable=False,
        default="preparation_export_only",
        server_default="preparation_export_only",
    )
    submission_status: Mapped[str] = mapped_column(
        String(48),
        nullable=False,
        default="draft_pending_hitl",
        server_default="draft_pending_hitl",
    )
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approval_notes: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")
    payment_execution_blocked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )


class BusinessPlan(Base, TenantScopedMixin):
    """Investor- and corporate-bank-ready business plan document record."""

    __tablename__ = "business_plans"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    executive_summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class FinancialProjection(Base, TenantScopedMixin):
    """Structured 12-month financial projections tied to BusinessPlan."""

    __tablename__ = "financial_projections"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    business_plan_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("business_plans.id", ondelete="CASCADE"), nullable=False
    )
    currency: Mapped[str] = mapped_column(String(12), nullable=False, default="AED")
    projection_months: Mapped[int] = mapped_column(Integer, nullable=False, default=12)
    projected_annual_revenue: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    projected_annual_expenses: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    assumptions_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    assumption_sources_json: Mapped[dict[str, str]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    monthly_breakdown_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
