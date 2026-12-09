"""Honest API availability metadata, manual portal fallback workflows, and health views."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

IntegrationStatus = Literal[
    "connected_sandbox",
    "connected_production",
    "configured",
    "manual_workflow_only",
    "degraded",
    "disabled",
]

ApiAvailability = Literal[
    "public_api_available",
    "sandbox_api_only",
    "partner_program_required",
    "no_public_api_manual_portal",
]

AuthType = Literal[
    "oauth2_client_credentials",
    "oauth2_mtls",
    "api_key",
    "hmac_webhook",
    "aws_sigv4",
    "smtp_or_api_key",
    "manual_portal_session",
]


class ProviderAvailabilityRecord(BaseModel):
    """Required Phase 14 API availability & capability contract for each external provider."""

    provider_key: str
    provider_name: str
    category: Literal[
        "government_registry",
        "free_zone_authority",
        "tax_authority",
        "regulatory_research",
        "corporate_banking",
        "email_notifications",
        "document_storage",
    ]
    environment: Literal["development", "sandbox", "staging", "production"]
    integration_status: IntegrationStatus
    api_availability: ApiAvailability
    api_documentation_url: str
    authentication_type: AuthType
    sandbox_availability: bool
    production_availability: bool
    supported_operations: list[str] = Field(default_factory=list)
    last_successful_test: datetime | None = None
    known_limitations: list[str] = Field(default_factory=list)
    circuit_state: str = "closed"
    last_error_classification: str | None = None


class ManualPortalWorkflowGuide(BaseModel):
    """Explicit manual document preparation & user-directed portal handoff when no API exists."""

    provider_key: str
    provider_name: str
    portal_url: str
    reason_api_unavailable: str
    scraping_prohibited: bool = True
    preparation_mode: Literal["manual_portal_handoff", "document_export_package"]
    checklist_steps: list[str] = Field(default_factory=list)
    export_formats: list[str] = Field(default_factory=lambda: ["docx", "pdf", "markdown"])
    prepared_payload_preview: dict[str, Any] = Field(default_factory=dict)


class IntegrationHealthSnapshot(BaseModel):
    """Structured health check result persisted to `integration_health_logs`."""

    provider_key: str
    environment: str
    healthy: bool
    latency_ms: int
    circuit_state: str
    error_category: str | None = None
    details: str
    checked_at: datetime
