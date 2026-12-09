"""Business workspace, startup profile, founders, shareholders, and activities models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantScopedMixin


class Workspace(Base, TenantScopedMixin):
    """Primary startup formation workspace owned by a tenant and user."""

    __tablename__ = "workspaces"

    owner_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    status: Mapped[str] = mapped_column(String(48), nullable=False, default="intake")
    current_gate_state: Mapped[str] = mapped_column(String(64), nullable=False, default="none")
    retention_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class StartupProfile(Base, TenantScopedMixin):
    """Intake operational profile for Dubai corporate formation."""

    __tablename__ = "startup_profiles"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    industry_sector: Mapped[str] = mapped_column(String(120), nullable=False)
    revenue_model: Mapped[str] = mapped_column(String(100), nullable=False)
    uae_local_trade: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    visa_quota_needed: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    office_preference: Mapped[str] = mapped_column(String(64), nullable=False, default="flexi_desk")
    founders_summary_redacted: Mapped[str] = mapped_column(Text, nullable=False, default="")
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False, default=dict)
    is_complete: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("false")
    )
    completion_percentage: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0"
    )
    last_saved_step: Mapped[str] = mapped_column(
        String(64), nullable=False, default="intake", server_default="intake"
    )


class Founder(Base, TenantScopedMixin):
    """Founder metadata using encrypted S3 document references instead of raw passport/Emirates ID."""

    __tablename__ = "founders"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    startup_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("startup_profiles.id", ondelete="CASCADE"), nullable=False
    )
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    nationality: Mapped[str] = mapped_column(String(100), nullable=False)
    is_uae_resident: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    role_title: Mapped[str] = mapped_column(String(100), nullable=False, default="Founder")
    # Strict privacy: NO raw passport or Emirates ID fields stored here.
    kyc_document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    identity_verification_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    encrypted_identity_ref: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Shareholder(Base, TenantScopedMixin):
    """Normalized shareholder cap-table record referencing secure KYC documents."""

    __tablename__ = "shareholders"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    startup_profile_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("startup_profiles.id", ondelete="CASCADE"), nullable=False
    )
    holder_name: Mapped[str] = mapped_column(String(200), nullable=False)
    holder_type: Mapped[str] = mapped_column(String(32), nullable=False, default="individual")
    ownership_percentage: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    share_count: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    is_ubo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    kyc_document_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True
    )
    identity_verification_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)


class BusinessActivity(Base, TenantScopedMixin):
    """Commercial business activities selected for DET or Free Zone licensing."""

    __tablename__ = "business_activities"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    activity_name: Mapped[str] = mapped_column(String(255), nullable=False)
    isic_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")


class JurisdictionPreference(Base, TenantScopedMixin):
    """Founder constraints and preferences guiding Mainland vs Free Zone scoring."""

    __tablename__ = "jurisdiction_preferences"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    preferred_pathway: Mapped[str | None] = mapped_column(String(32), nullable=True)
    preferred_authority: Mapped[str | None] = mapped_column(String(64), nullable=True)
    requires_mainland_direct_trade: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    requires_gov_tender_eligibility: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    notes: Mapped[str] = mapped_column(Text, nullable=False, default="")


class WorkspaceShare(Base, TenantScopedMixin):
    """Granular tenant-scoped sharing grant for a workspace or single generated artifact."""

    __tablename__ = "workspace_shares"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    artifact_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("generated_artifacts.id", ondelete="CASCADE"),
        nullable=True,
    )
    shared_with_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    granted_by_user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    access_level: Mapped[str] = mapped_column(String(32), nullable=False, default="view")
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
