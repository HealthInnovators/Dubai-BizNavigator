"""SQLAlchemy 2 models for External Integration Registry, Health Monitoring, & Webhooks."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin


class ExternalIntegrationRecord(Base, TimestampMixin):
    """Persisted API availability & operational status registry per external provider."""

    __tablename__ = "external_integrations"

    provider_key: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)
    provider_name: Mapped[str] = mapped_column(String(160), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    environment: Mapped[str] = mapped_column(String(32), nullable=False, default="sandbox")
    integration_status: Mapped[str] = mapped_column(String(64), nullable=False)
    api_availability: Mapped[str] = mapped_column(String(64), nullable=False)
    api_documentation_url: Mapped[str] = mapped_column(String(512), nullable=False)
    authentication_type: Mapped[str] = mapped_column(String(64), nullable=False)
    sandbox_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    production_available: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    supported_operations: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    known_limitations: Mapped[list[str]] = mapped_column(JSONB, nullable=False, default=list)
    circuit_state: Mapped[str] = mapped_column(String(32), nullable=False, default="closed")
    last_successful_test_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error_classification: Mapped[str | None] = mapped_column(String(64), nullable=True)


class IntegrationHealthLog(Base, TimestampMixin):
    """Append-only connectivity health check log for external integrations."""

    __tablename__ = "integration_health_logs"

    integration_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("external_integrations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    provider_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    environment: Mapped[str] = mapped_column(String(32), nullable=False)
    healthy: Mapped[bool] = mapped_column(Boolean, nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    circuit_state: Mapped[str] = mapped_column(String(32), nullable=False, default="closed")
    error_category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    details: Mapped[str] = mapped_column(Text, nullable=False, default="")


class IntegrationWebhookEvent(Base, TimestampMixin):
    """Persisted webhook deliveries audited strictly with HMAC-SHA256 verification."""

    __tablename__ = "integration_webhook_events"

    provider_key: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    external_event_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False)
    event_type: Mapped[str] = mapped_column(String(120), nullable=False, default="callback")
    payload_sanitized_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
