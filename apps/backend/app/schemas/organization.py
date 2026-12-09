"""Pydantic v2 organization, RBAC membership, invitation, workspace, and sharing schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.rbac import SystemRole


class OrganizationCreateRequest(BaseModel):
    """Create a new tenant organization for the currently authenticated user."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=200)
    slug: str = Field(..., min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$")
    data_region: str = Field(default="me-central-1", min_length=2, max_length=64)


class OrganizationUpdateRequest(BaseModel):
    """Update organization settings inside the active tenant."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=200)
    data_region: str | None = Field(default=None, min_length=2, max_length=64)
    settings_json: dict[str, Any] | None = None


class OrganizationResponse(BaseModel):
    """Tenant organization representation."""

    id: uuid.UUID
    name: str
    slug: str
    status: str
    data_region: str
    settings_json: dict[str, Any]
    created_at: datetime


class OrganizationMemberResponse(BaseModel):
    """Organization teammate membership and assigned RBAC role."""

    member_id: uuid.UUID
    user_id: uuid.UUID
    email: str
    full_name: str
    role: str
    is_active: bool
    email_verified: bool
    joined_at: datetime


class MemberRoleUpdateRequest(BaseModel):
    """Assign a validated RBAC role to an existing organization member."""

    model_config = ConfigDict(extra="forbid")

    role: SystemRole


class InvitationCreateRequest(BaseModel):
    """Invite a new user email into the active organization with an RBAC role."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=5, max_length=255)
    role: SystemRole = SystemRole.FOUNDER


class InvitationResponse(BaseModel):
    """Issued organization invitation status record."""

    id: uuid.UUID
    email: str
    role: str
    status: str
    expires_at: datetime
    created_at: datetime
    invite_debug_token: str | None = None


class InvitationAcceptRequest(BaseModel):
    """Accept an organization invitation and establish verified credentials."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=16, max_length=512)
    full_name: str = Field(..., min_length=2, max_length=200)
    password: str = Field(..., min_length=10, max_length=128)


class WorkspaceCreateRequest(BaseModel):
    """Create a business setup workspace inside the verified organization."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=2, max_length=200)
    company_name: str | None = Field(default=None, min_length=2, max_length=200)
    industry_sector: str | None = Field(default=None, min_length=2, max_length=120)


class WorkspaceUpdateRequest(BaseModel):
    """Update workspace metadata."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=200)
    status: str | None = Field(default=None, min_length=2, max_length=48)


class WorkspaceResponse(BaseModel):
    """Business setup workspace summary."""

    id: uuid.UUID
    tenant_id: uuid.UUID
    owner_user_id: uuid.UUID
    name: str
    status: str
    current_gate_state: str
    created_at: datetime
    updated_at: datetime


class WorkspaceShareCreateRequest(BaseModel):
    """Grant workspace-wide or single-artifact access to an authorized teammate."""

    model_config = ConfigDict(extra="forbid")

    shared_with_user_id: uuid.UUID
    artifact_id: uuid.UUID | None = None
    access_level: Literal["view", "review", "edit"] = "view"
    expires_at: datetime | None = None


class WorkspaceShareResponse(BaseModel):
    """Active workspace or artifact sharing grant."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    artifact_id: uuid.UUID | None = None
    shared_with_user_id: uuid.UUID
    recipient_email: str
    recipient_name: str
    granted_by_user_id: uuid.UUID
    access_level: str
    expires_at: datetime | None = None
    created_at: datetime


class ArtifactSummaryResponse(BaseModel):
    """Generated business plan or compliance artifact metadata accessible to caller."""

    id: uuid.UUID
    workspace_id: uuid.UUID
    artifact_type: str
    vfs_path: str
    sha256_checksum: str
    version: int
    created_at: datetime


class AuditLogResponse(BaseModel):
    """Redacted security and authorization audit log record."""

    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    workspace_id: uuid.UUID | None = None
    action: str
    resource_type: str
    resource_id: str
    details_redacted: dict[str, Any]
    ip_address: str | None = None
    created_at: datetime
