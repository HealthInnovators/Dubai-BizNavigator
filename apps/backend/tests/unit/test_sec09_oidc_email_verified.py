"""Unit tests for SEC-09: OIDC must not match/link existing accounts on unverified emails."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from httpx import ASGITransport, AsyncClient

from app.core.config import Environment, Settings
from app.core.oidc import OIDCProviderConfig
from app.main import create_app
from app.repositories.identity_repo import MembershipLookup


def _unit_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        LANGFUSE_ENABLED=False,
        LOG_JSON=False,
    )


def _mock_db() -> MagicMock:
    db = MagicMock()

    @asynccontextmanager
    async def _ctx(*_args: object, **_kwargs: object):
        yield MagicMock()

    db.tenant_session = _ctx
    db.system_session = _ctx
    db.ping = AsyncMock(return_value=False)
    db.dispose = AsyncMock()
    return db


async def test_oidc_rejects_unverified_email_matching_existing_account() -> None:
    """OIDC callback must reject matching/linking existing user when email_verified is false."""
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public_pem = (
        private_key.public_key()
        .public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        .decode("utf-8")
    )
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )

    settings = _unit_settings()
    app = create_app(settings)
    provider = "corp-sso"
    issuer = "https://idp.example.ae"
    client_id = "dbn-web"
    victim_tenant = uuid.uuid4()
    victim_user_id = uuid.uuid4()
    victim_user = SimpleNamespace(
        id=victim_user_id,
        email="victim@company.ae",
        email_verified=True,
    )

    mock_repo = MagicMock()
    mock_repo.lookup_oidc_identity = AsyncMock(return_value=None)
    mock_repo.lookup_memberships_by_email = AsyncMock(
        return_value=[
            MembershipLookup(
                tenant_id=victim_tenant,
                user_id=victim_user_id,
                org_name="Victim Corp",
                org_slug="victim-corp",
                role_name="organization_admin",
                is_active=True,
            )
        ]
    )
    mock_repo.get_user_with_role = AsyncMock(return_value=(victim_user, "organization_admin"))
    mock_repo.link_oidc_identity = AsyncMock()
    mock_repo.mark_email_verified_for_tenant = AsyncMock()
    mock_repo.create_user_session = AsyncMock()
    mock_repo.record_audit_log = AsyncMock()

    now = datetime.now(UTC)
    for claim_val in (False, "false"):
        id_token = jwt.encode(
            {
                "iss": issuer,
                "aud": client_id,
                "sub": f"attacker-sub-{claim_val}",
                "email": "victim@company.ae",
                "email_verified": claim_val,
                "name": "Attacker",
                "iat": int(now.timestamp()),
                "exp": int((now + timedelta(minutes=5)).timestamp()),
            },
            private_pem,
            algorithm="RS256",
        )

        async with app.router.lifespan_context(app):
            app.state.container.database = _mock_db()
            app.state.container.oidc_verifier.register_provider(
                OIDCProviderConfig(
                    name=provider,
                    display_name="Corp SSO",
                    issuer=issuer,
                    client_id=client_id,
                    public_key_pem=public_pem,
                    algorithms=["RS256"],
                )
            )
            with patch("app.api.v1.endpoints.auth.IdentityRepository", return_value=mock_repo):
                transport = ASGITransport(app=app)
                async with AsyncClient(transport=transport, base_url="http://test") as client:
                    resp = await client.post(
                        f"/api/v1/auth/oidc/{provider}/callback",
                        json={"id_token": id_token},
                    )
                    assert resp.status_code == 401
                    mock_repo.link_oidc_identity.assert_not_awaited()
