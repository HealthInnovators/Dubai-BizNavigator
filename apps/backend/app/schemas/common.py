"""Foundational Pydantic v2 API request, response, auth, error, and SSE schemas."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.auth import (
    AuthenticatedPrincipalResponse as AuthenticatedPrincipalResponse,
)
from app.schemas.auth import (
    LoginRequest as LoginRequest,
)
from app.schemas.auth import (
    RegisterOrganizationRequest as RegisterOrganizationRequest,
)
from app.schemas.auth import (
    TokenResponse as TokenResponse,
)


class JobStatus(StrEnum):
    """Lifecycle states for asynchronous background workflow execution."""

    QUEUED = "queued"
    RUNNING = "running"
    AWAITING_HITL = "awaiting_hitl"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class HealthResponse(BaseModel):
    """Liveness response schema."""

    status: str = "ok"
    app: str
    version: str
    environment: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))


class ReadinessResponse(BaseModel):
    """Readiness probe schema inspecting subsystem dependencies."""

    status: str
    environment: str
    checks: dict[str, bool]


class ErrorDetail(BaseModel):
    """Structured error payload."""

    code: str
    message: str
    trace_id: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorEnvelope(BaseModel):
    """Standard non-2xx API error wrapper."""

    error: ErrorDetail


class WorkflowJobCreateRequest(BaseModel):
    """Request payload to enqueue an asynchronous workflow job."""

    model_config = ConfigDict(extra="forbid")

    session_id: str = Field(..., min_length=3, max_length=64)
    workflow_type: str = Field(default="foundation_diagnostic", min_length=3, max_length=64)
    input_payload: dict[str, Any] = Field(default_factory=dict)


class WorkflowJobResponse(BaseModel):
    """Response representation of a decoupled asynchronous workflow job."""

    job_id: str
    tenant_id: str
    session_id: str
    workflow_type: str
    status: JobStatus
    trace_id: str | None = None
    created_at: datetime
    updated_at: datetime
    message: str = ""


class StreamEventSchema(BaseModel):
    """Typed Server-Sent Event payload for real-time execution updates."""

    event_id: str
    event_type: str
    job_id: str
    status: JobStatus
    message: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    data: dict[str, Any] = Field(default_factory=dict)
