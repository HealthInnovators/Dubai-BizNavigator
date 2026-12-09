"""Corporate banking partners, KYB requirements, assessments, packages, and logs."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Numeric, String, Text, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantScopedMixin, TimestampMixin


class BankingPartner(Base, TimestampMixin):
    """Registered UAE corporate banking partner catalog."""

    __tablename__ = "banking_partners"

    partner_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String(150), nullable=False)
    supports_mtls: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_sandbox: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    api_base_url: Mapped[str] = mapped_column(String(512), nullable=False, default="")


class BankingRequirement(Base, TimestampMixin):
    """KYB/KYC checklist rules associated with a banking partner and licence category."""

    __tablename__ = "banking_requirements"

    partner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("banking_partners.id", ondelete="CASCADE"), nullable=False
    )
    licence_category: Mapped[str] = mapped_column(String(64), nullable=False)
    requirement_code: Mapped[str] = mapped_column(String(64), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    mandatory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class BankingReadinessAssessment(Base, TenantScopedMixin):
    """Computed banking readiness evaluation for a startup workspace."""

    __tablename__ = "banking_readiness_assessments"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    partner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("banking_partners.id", ondelete="RESTRICT"), nullable=False
    )
    readiness_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    missing_items: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    summary_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    dimension_scores_json: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    score_methodology_disclaimer: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="Internal KYB completeness score only; not a bank approval probability.",
        server_default="Internal KYB completeness score only; not a bank approval probability.",
    )


class BankingPackage(Base, TenantScopedMixin):
    """Compiled corporate banking submission package gated by HITL sign-off."""

    __tablename__ = "banking_packages"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    partner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("banking_partners.id", ondelete="RESTRICT"), nullable=False
    )
    business_plan_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("business_plans.id", ondelete="SET NULL"), nullable=True
    )
    document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    kyc_checklist_snapshot: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    hitl_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    submission_status: Mapped[str] = mapped_column(String(48), nullable=False, default="draft")
    is_sandbox: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    approved_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_partner_integration: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    transaction_execution_blocked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("true")
    )
    partner_reference_id: Mapped[str | None] = mapped_column(String(128), nullable=True)


class BankingIntegrationLog(Base, TenantScopedMixin):
    """Redacted outbound API and inbound HMAC webhook audit log for banking partners."""

    __tablename__ = "banking_integration_logs"

    package_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("banking_packages.id", ondelete="SET NULL"), nullable=True
    )
    partner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("banking_partners.id", ondelete="RESTRICT"), nullable=False
    )
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True, index=True)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    endpoint: Mapped[str] = mapped_column(String(255), nullable=False)
    http_status: Mapped[int | None] = mapped_column(nullable=True)
    request_summary_redacted: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    response_summary_redacted: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    is_sandbox: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
