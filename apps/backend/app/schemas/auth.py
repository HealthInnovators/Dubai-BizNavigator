"""Pydantic v2 authentication, token lifecycle, session, and OIDC schemas."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrganizationMembershipSummary(BaseModel):
    """Summary of an organization membership belonging to the signed-in email."""

    organization_id: uuid.UUID
    organization_name: str
    organization_slug: str
    role: str
    user_id: uuid.UUID


class EmailRequest(BaseModel):
    @field_validator("email", check_fields=False)
    @classmethod
    def validate_email(cls, value: str) -> str:
        from app.core.email_validation import normalize_email
        from app.core.exceptions import ValidationError

        try:
            return normalize_email(value)
        except ValidationError:
            raise ValueError("Invalid email address.") from None


class RegisterOrganizationRequest(EmailRequest):
    """Create a user account and optional initial organization (defaults to personal org)."""

    model_config = ConfigDict(extra="forbid")

    organization_name: str | None = Field(default=None, min_length=2, max_length=200)
    organization_slug: str | None = Field(
        default=None, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$"
    )
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=10, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=200)


class LoginRequest(EmailRequest):
    """Authenticate by email/password with optional target organization scope."""

    model_config = ConfigDict(extra="forbid")

    organization_id: uuid.UUID | None = None
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """Issued JWT Bearer access token and rotatable refresh token response."""

    access_token: str
    refresh_token: str | None = None
    token_type: str = "bearer"  # noqa: S105 - OAuth2 token type scheme, not a password
    expires_in: int = 900
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    role: str
    email_verified: bool = False
    organizations: list[OrganizationMembershipSummary] = Field(default_factory=list)
    verification_debug_token: str | None = None


class RefreshTokenRequest(BaseModel):
    """Request access token renewal by rotating a valid refresh token."""

    model_config = ConfigDict(extra="forbid")

    refresh_token: str = Field(..., min_length=16, max_length=512)


class VerifyEmailRequest(BaseModel):
    """Redeem single-use email verification token."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=16, max_length=512)


class ResendVerificationRequest(EmailRequest):
    """Request a fresh email verification dispatch."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=5, max_length=255)
    organization_id: uuid.UUID | None = None


class PasswordResetRequest(EmailRequest):
    """Initiate single-use password recovery workflow for an email address."""

    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=5, max_length=255)
    organization_id: uuid.UUID | None = None


class PasswordResetConfirmRequest(BaseModel):
    """Confirm password recovery with token and new password."""

    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=16, max_length=512)
    new_password: str = Field(..., min_length=10, max_length=128)


class AuthMessageResponse(BaseModel):
    """Generic status confirmation payload for verification/reset/logout actions."""

    status: str = "ok"
    message: str
    debug_token: str | None = None


class SwitchOrganizationRequest(BaseModel):
    """Switch active JWT session to another organization the user belongs to."""

    model_config = ConfigDict(extra="forbid")

    organization_id: uuid.UUID
    password: str | None = Field(default=None, min_length=1, max_length=128, repr=False)


class ProfileUpdateRequest(BaseModel):
    """Update authenticated user profile attributes."""

    model_config = ConfigDict(extra="forbid")

    full_name: str = Field(..., min_length=2, max_length=200)


class AuthenticatedPrincipalResponse(BaseModel):
    """Verified identity response returned by `/api/v1/auth/me`."""

    user_id: uuid.UUID
    tenant_id: uuid.UUID
    role: str
    session_jti: str
    email: str = ""
    full_name: str = ""
    email_verified: bool = False
    permissions: list[str] = Field(default_factory=list)
    organizations: list[OrganizationMembershipSummary] = Field(default_factory=list)


class UserSessionResponse(BaseModel):
    """Active or revoked session descriptor returned by `/api/v1/auth/sessions`."""

    id: uuid.UUID
    jti: str
    created_at: datetime
    expires_at: datetime
    revoked_at: datetime | None = None
    user_agent: str | None = None
    ip_address: str | None = None
    is_current: bool = False


class OIDCProviderResponse(BaseModel):
    """Public metadata for an enabled OAuth2/OIDC provider."""

    name: str
    display_name: str
    issuer: str
    client_id: str
    authorization_endpoint: str | None = None


class OIDCCallbackRequest(BaseModel):
    """Complete OAuth2/OIDC login or onboarding with a signed ID token."""

    model_config = ConfigDict(extra="forbid")

    id_token: str = Field(..., min_length=20)
    organization_id: uuid.UUID | None = None
    organization_name: str | None = Field(default=None, min_length=2, max_length=200)
    organization_slug: str | None = Field(
        default=None, min_length=2, max_length=100, pattern=r"^[a-z0-9-]+$"
    )
