"""Security primitives: JWT tokens with JTI session binding and Argon2id hashing."""

from __future__ import annotations

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from difflib import SequenceMatcher
from typing import Any

import jwt
from pwdlib import PasswordHash
from pydantic import BaseModel

from app.core.config import Settings
from app.core.exceptions import AuthenticationError

_password_hash = PasswordHash.recommended()


class TokenClaims(BaseModel):
    """Typed JWT access token claims binding user, tenant scope, and session ID."""

    sub: str
    tenant_id: str
    role: str = "founder"
    jti: str
    exp: int
    iat: int


@dataclass(frozen=True)
class AuthContext:
    """Verified authentication principal resolved exclusively from signed JWT + DB session."""

    user_id: uuid.UUID
    tenant_id: uuid.UUID
    role: str
    jti: str


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored Argon2 hash."""
    return _password_hash.verify(plain_password, hashed_password)


def hash_one_time_token(raw_token: str) -> str:
    """Compute a deterministic SHA-256 digest for single-use verification/reset/refresh tokens."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def compute_content_hash(content: str) -> str:
    """Compute normalized SHA-256 hash to prevent storing duplicate semantic facts."""
    normalized = " ".join(content.lower().split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def is_near_duplicate(candidate: str, existing: str, *, threshold: float = 0.90) -> bool:
    """Detect exact or near-duplicate factual statements cleanly."""
    c_norm = " ".join(candidate.lower().split())
    e_norm = " ".join(existing.lower().split())
    if c_norm == e_norm:
        return True
    return SequenceMatcher(None, c_norm, e_norm).ratio() >= threshold


def generate_opaque_token(nbytes: int = 36) -> tuple[str, str]:
    """Generate a high-entropy URL-safe opaque token and its SHA-256 storage hash."""
    raw = secrets.token_urlsafe(nbytes)
    return raw, hash_one_time_token(raw)


def generate_tenant_refresh_token(tenant_id: uuid.UUID) -> tuple[str, str]:
    """Generate a tenant-prefixed opaque refresh token and its full SHA-256 digest."""
    secret = secrets.token_urlsafe(36)
    token = f"{tenant_id.hex}.{secret}"
    return token, hash_one_time_token(token)


def parse_tenant_refresh_token(refresh_token: str) -> tuple[uuid.UUID, str]:
    """Extract tenant UUID prefix and verify digest source for a refresh token."""
    parts = refresh_token.strip().split(".", 1)
    if len(parts) != 2 or not parts[0] or not parts[1]:
        raise AuthenticationError("Malformed refresh token format.")
    try:
        tenant_id = uuid.UUID(parts[0])
    except ValueError as exc:
        raise AuthenticationError("Malformed tenant scope in refresh token.") from exc
    return tenant_id, hash_one_time_token(refresh_token.strip())


def create_access_token(
    *,
    subject: str,
    tenant_id: str,
    role: str,
    jti: str,
    settings: Settings,
    expires_delta: timedelta | None = None,
) -> str:
    """Encode a signed JWT access token containing verified tenant and session JTI."""
    now = datetime.now(UTC)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
    payload: dict[str, Any] = {
        "sub": subject,
        "tenant_id": tenant_id,
        "role": role,
        "jti": jti,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    return jwt.encode(
        payload,
        settings.JWT_SECRET_KEY.get_secret_value(),
        algorithm=settings.JWT_ALGORITHM,
    )


def decode_access_token(token: str, settings: Settings) -> TokenClaims:
    """Decode and validate a JWT access token."""
    try:
        decoded = jwt.decode(
            token,
            settings.JWT_SECRET_KEY.get_secret_value(),
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "tenant_id", "jti", "iat", "exp"]},
        )
        return TokenClaims.model_validate(decoded)
    except Exception:
        raise AuthenticationError("Invalid or expired access token.") from None
