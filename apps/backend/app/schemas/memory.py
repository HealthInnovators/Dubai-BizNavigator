"""Pydantic v2 request and response schemas for Mem0 memory lifecycle and governance."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.memory.privacy import MemoryCategory


class MemoryCreateRequest(BaseModel):
    """Create a consented, PII-screened long-term memory entry."""

    model_config = ConfigDict(extra="forbid")

    content: str = Field(..., min_length=5, max_length=4000)
    category: MemoryCategory = MemoryCategory.BUSINESS
    workspace_id: uuid.UUID | None = None
    retention_days: int | None = Field(default=None, ge=1, le=3650)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryUpdateRequest(BaseModel):
    """Update existing memory content cleanly."""

    model_config = ConfigDict(extra="forbid")

    content: str = Field(..., min_length=5, max_length=4000)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MemoryConsentRequest(BaseModel):
    """Grant or revoke explicit user consent for retaining a specific memory category."""

    model_config = ConfigDict(extra="forbid")

    category: MemoryCategory
    granted: bool
    retention_days: int = Field(default=365, ge=1, le=3650)


class MemoryConsentResponse(BaseModel):
    """Persisted user consent record representation."""

    id: uuid.UUID
    category: str
    granted: bool
    retention_days: int
    consent_version: str
    granted_at: datetime | None = None
    revoked_at: datetime | None = None


class OrganizationMemoryPolicyUpdateRequest(BaseModel):
    """Configure organization-level Mem0 retention and consent policies."""

    model_config = ConfigDict(extra="forbid")

    memory_enabled: bool | None = None
    allow_user_memory: bool | None = None
    allow_business_memory: bool | None = None
    allow_licensing_memory: bool | None = None
    allow_compliance_memory: bool | None = None
    allow_banking_memory: bool | None = None
    default_retention_days: int | None = Field(default=None, ge=1, le=3650)
    require_explicit_consent: bool | None = None
    auto_redact_sensitive: bool | None = None


class OrganizationMemoryPolicyResponse(BaseModel):
    """Organization Mem0 governance policy representation."""

    id: uuid.UUID
    tenant_id: uuid.UUID
    memory_enabled: bool
    allow_user_memory: bool
    allow_business_memory: bool
    allow_licensing_memory: bool
    allow_compliance_memory: bool
    allow_banking_memory: bool
    default_retention_days: int
    require_explicit_consent: bool
    auto_redact_sensitive: bool


class MemoryAuditLogResponse(BaseModel):
    """Immutable memory access/mutation audit log item."""

    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    memory_record_id: uuid.UUID | None = None
    action: str
    reason: str
    trace_id: str | None = None
    created_at: datetime
