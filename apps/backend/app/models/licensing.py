"""Licensing pathway recommendations, jurisdiction options, cost estimates, and sources."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantScopedMixin, TimestampMixin


class LicensingSource(Base, TimestampMixin):
    """Authoritative official UAE licensing portal catalog (global reference)."""

    __tablename__ = "licensing_sources"

    authority: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    domain: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    official_url: Mapped[str] = mapped_column(String(500), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ActivityCode(Base, TimestampMixin):
    """Official UAE DET / Free Zone commercial activity code catalog."""

    __tablename__ = "activity_codes"

    authority: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    licence_category: Mapped[str] = mapped_column(String(64), nullable=False)
    requires_external_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    external_authority: Mapped[str | None] = mapped_column(String(100), nullable=True)


class LicensingRecommendation(Base, TenantScopedMixin):
    """Scored jurisdiction recommendation generated for a startup workspace."""

    __tablename__ = "licensing_recommendations"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    pathway: Mapped[str] = mapped_column(String(32), nullable=False)
    recommended_authority: Mapped[str] = mapped_column(String(100), nullable=False)
    licence_type: Mapped[str] = mapped_column(String(100), nullable=False)
    visa_capacity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    mainland_trading_notes: Mapped[str] = mapped_column(Text, nullable=False, default="")
    source_urls: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    confidence_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False, default=0.0)
    trace_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    recommendation_version: Mapped[int] = mapped_column(
        Integer, nullable=False, default=1, server_default="1"
    )
    matrix_snapshot_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    selected_jurisdiction: Mapped[str | None] = mapped_column(String(100), nullable=True)
    selected_licence_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    user_decision: Mapped[str | None] = mapped_column(String(32), nullable=True)
    decision_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decision_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    decision_notes: Mapped[str] = mapped_column(Text, nullable=False, default="", server_default="")


class JurisdictionOption(Base, TenantScopedMixin):
    """Candidate Mainland/Free Zone option scored during comparison."""

    __tablename__ = "jurisdiction_options"

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False
    )
    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("licensing_recommendations.id", ondelete="CASCADE"),
        nullable=False,
    )
    pathway: Mapped[str] = mapped_column(String(32), nullable=False)
    authority_code: Mapped[str] = mapped_column(String(64), nullable=False)
    licence_track: Mapped[str] = mapped_column(String(64), nullable=False)
    score_out_of_100: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    foreign_ownership_pct: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    mainland_restrictions: Mapped[str] = mapped_column(Text, nullable=False, default="")


class LicensingCostEstimate(Base, TenantScopedMixin):
    """Itemized AED setup cost estimate linked to a licensing recommendation."""

    __tablename__ = "licensing_cost_estimates"

    recommendation_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("licensing_recommendations.id", ondelete="CASCADE"),
        nullable=False,
    )
    cost_item: Mapped[str] = mapped_column(String(150), nullable=False)
    estimated_min_aed: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    estimated_max_aed: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    frequency: Mapped[str] = mapped_column(String(32), nullable=False, default="annual")
