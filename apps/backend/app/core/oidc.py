"""Extensible OAuth2/OIDC identity verification adapter supporting JWKS and public keys."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import jwt
from jwt import PyJWKClient
from pydantic import BaseModel

from app.core.config import Settings
from app.core.email_validation import normalize_email
from app.core.exceptions import AuthenticationError, ValidationError


class OIDCProviderConfig(BaseModel):
    """Registered external OAuth2/OIDC identity provider configuration."""

    name: str
    display_name: str
    issuer: str
    client_id: str
    jwks_uri: str | None = None
    public_key_pem: str | None = None
    algorithms: list[
        Literal["RS256", "RS384", "RS512", "ES256", "ES384", "ES512", "PS256", "PS384", "PS512"]
    ] = ["RS256"]
    authorization_endpoint: str | None = None


@dataclass(frozen=True)
class OIDCIdentityClaims:
    """Normalized verified claims extracted from an external OIDC ID token."""

    provider: str
    subject: str
    email: str
    email_verified: bool
    full_name: str
    raw_claims: dict[str, Any]


class OIDCVerifierPort(Protocol):
    """Port interface enabling swappable OIDC token verification providers."""

    def list_providers(self) -> list[OIDCProviderConfig]:
        """Return configured OIDC providers safe for public discovery responses."""
        ...

    def verify_id_token(self, *, provider_name: str, id_token: str) -> OIDCIdentityClaims:
        """Verify external ID token signature, audience, issuer, and claims."""
        ...


class ConfiguredOIDCVerifier:
    """PyJWT / PyJWK OIDC verifier validating RS256/ES256 tokens from configured providers."""

    def __init__(self, settings: Settings) -> None:
        self._providers: dict[str, OIDCProviderConfig] = {}
        raw = settings.OIDC_PROVIDERS_JSON.strip() or "[]"
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            parsed = []
        if isinstance(parsed, list):
            for entry in parsed:
                cfg = OIDCProviderConfig.model_validate(entry)
                self._providers[cfg.name.lower()] = cfg

    def register_provider(self, config: OIDCProviderConfig) -> None:
        """Dynamically register an OIDC provider (primarily for runtime/test wiring)."""
        self._providers[config.name.lower()] = config

    def list_providers(self) -> list[OIDCProviderConfig]:
        """List registered OIDC providers."""
        return list(self._providers.values())

    def verify_id_token(self, *, provider_name: str, id_token: str) -> OIDCIdentityClaims:
        """Validate signed OIDC JWT ID token against provider's PEM key or JWKS endpoint."""
        cfg = self._providers.get(provider_name.lower())
        if cfg is None:
            raise ValidationError(f"Unsupported or unconfigured OIDC provider '{provider_name}'.")

        signing_key: Any
        if cfg.public_key_pem:
            signing_key = cfg.public_key_pem
        elif cfg.jwks_uri:
            try:
                jwk_client = PyJWKClient(cfg.jwks_uri)
                signing_key = jwk_client.get_signing_key_from_jwt(id_token).key
            except Exception:
                raise AuthenticationError("OIDC signing key unavailable.") from None
        else:
            raise ValidationError(
                f"OIDC provider '{cfg.name}' lacks both public_key_pem and jwks_uri."
            )

        try:
            claims = jwt.decode(
                id_token,
                signing_key,
                algorithms=cfg.algorithms,
                audience=cfg.client_id,
                issuer=cfg.issuer,
                options={"require": ["sub", "email", "exp"]},
            )
        except Exception:
            raise AuthenticationError("Invalid OIDC ID token.") from None

        if not isinstance(claims.get("email"), str) or not isinstance(claims.get("sub"), str):
            raise AuthenticationError("OIDC identity claims have invalid types.")
        try:
            email = normalize_email(claims["email"])
        except ValidationError:
            raise AuthenticationError("OIDC email claim is invalid.") from None
        sub = claims["sub"].strip()
        if not email or not sub:
            raise AuthenticationError("OIDC ID token missing mandatory 'sub' or 'email' claim.")

        full_name = str(claims.get("name") or email.split("@")[0]).strip()
        email_verified = claims.get("email_verified") is True
        return OIDCIdentityClaims(
            provider=cfg.name,
            subject=sub,
            email=email,
            email_verified=email_verified,
            full_name=full_name,
            raw_claims=dict(claims),
        )
