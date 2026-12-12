"""Pydantic v2 API schemas for Phase 14 External API & Integration Framework."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.integrations.metadata import (
    IntegrationHealthSnapshot,
    ManualPortalWorkflowGuide,
    ProviderAvailabilityRecord,
)


class ExecuteIntegrationRequest(BaseModel):
    """Execute an external provider operation through auth, validation, rate limit & breaker."""

    model_config = ConfigDict(extra="forbid")

    payload: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str | None = Field(default=None, max_length=64)


class ExecuteIntegrationResponse(BaseModel):
    """Standardized integration execution outcome."""

    provider_key: str
    environment: str
    idempotency_key: str
    result: dict[str, Any]
    availability: ProviderAvailabilityRecord


class WebhookReceiptResponse(BaseModel):
    """Verified webhook acknowledgement response."""

    event_record_id: uuid.UUID
    provider_key: str
    external_event_id: str
    signature_valid: bool
    processing_status: str
    duplicate_delivery: bool = False
    received_at: datetime


class WebhookEventSummary(BaseModel):
    """Sanitized persisted webhook log entry."""

    id: uuid.UUID
    provider_key: str
    external_event_id: str
    idempotency_key: str
    signature_valid: bool
    processing_status: str
    event_type: str
    payload_sanitized_json: dict[str, Any]
    received_at: datetime


class IntegrationHealthSweepResponse(BaseModel):
    """Aggregate health status across all registered external providers."""

    environment: str
    checked_at: datetime
    total_providers: int
    healthy_count: int
    unhealthy_count: int
    results: list[IntegrationHealthSnapshot]


class ProviderDetailResponse(BaseModel):
    """Full provider availability profile paired with optional manual portal handoff guide."""

    availability: ProviderAvailabilityRecord
    manual_workflow_guide: ManualPortalWorkflowGuide | None = None
