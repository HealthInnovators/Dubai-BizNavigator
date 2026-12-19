"""Unit tests for SEC-08: prevent unverified cross-tenant enumeration and org switching."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import ASGITransport, AsyncClient

from app.core.config import Environment, Settings
from app.core.security import create_access_token
from app.main import create_app
from app.repositories.identity_repo import MembershipLookup


def _unit_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        LANGFUSE_ENABLED=False,
        LOG_JSON=False,
    )


def _mock_db_with_session(session_obj: object) -> MagicMock:
    db = MagicMock()

    @asynccontextmanager
    async def _ctx(*_args: object, **_kwargs: object):
        yield session_obj

    db.tenant_session = _ctx
    db.system_session = _ctx
    db.ping = AsyncMock(return_value=False)
    db.dispose = AsyncMock()
    return db


async def test_unverified_user_cannot_switch_org_or_list_other_orgs_in_me() -> None:
    """Unverified account must not discover victim orgs in /auth/me or switch into them."""
    settings = _unit_settings()
    app = create_app(settings)

    attacker_tenant = uuid.uuid4()
    victim_tenant = uuid.uuid4()
    attacker_user_id = uuid.uuid4()
    victim_user_id = uuid.uuid4()
    jti = uuid.uuid4().hex

    token = create_access_token(
        subject=str(attacker_user_id),
        tenant_id=str(attacker_tenant),
        role="organization_admin",
        jti=jti,
        settings=settings,
    )

    attacker_user = SimpleNamespace(
        id=attacker_user_id,
        email="victim@company.ae",
        full_name="Attacker",
        email_verified=False,
    )
    victim_user = SimpleNamespace(
        id=victim_user_id,
        email="victim@company.ae",
        full_name="Victim",
        email_verified=True,
    )
    memberships = [
        MembershipLookup(
            tenant_id=victim_tenant,
            user_id=victim_user_id,
            org_name="Victim Corp",
            org_slug="victim-corp",
            role_name="organization_admin",
            is_active=True,
        ),
        MembershipLookup(
            tenant_id=attacker_tenant,
            user_id=attacker_user_id,
            org_name="Attacker Org",
            org_slug="attacker-org",
            role_name="organization_admin",
            is_active=True,
        ),
    ]

    mock_repo = MagicMock()
    mock_repo.resolve_active_session_role = AsyncMock(return_value="organization_admin")
    mock_repo.get_user_by_id = AsyncMock(return_value=attacker_user)
    mock_repo.lookup_memberships_by_email = AsyncMock(return_value=memberships)
    mock_repo.get_user_with_role = AsyncMock(return_value=(victim_user, "organization_admin"))
    mock_repo.create_user_session = AsyncMock()
    mock_repo.record_audit_log = AsyncMock()

    async with app.router.lifespan_context(app):
        app.state.container.database = _mock_db_with_session(MagicMock())
        with (
            patch("app.api.deps.IdentityRepository", return_value=mock_repo),
            patch("app.api.v1.endpoints.auth.IdentityRepository", return_value=mock_repo),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                me_resp = await client.get(
                    "/api/v1/auth/me",
                    headers={"Authorization": f"Bearer {token}"},
                )
                assert me_resp.status_code == 200
                org_ids = [o["organization_id"] for o in me_resp.json()["organizations"]]
                assert str(victim_tenant) not in org_ids

                switch_resp = await client.post(
                    "/api/v1/auth/switch-organization",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"organization_id": str(victim_tenant)},
                )
                assert switch_resp.status_code in {401, 403}


async def test_verified_user_cannot_switch_into_unverified_target_membership() -> None:
    """Even if current user is verified, target user must also have email_verified=True."""
    settings = _unit_settings()
    app = create_app(settings)

    tenant_a = uuid.uuid4()
    tenant_b = uuid.uuid4()
    user_a_id = uuid.uuid4()
    user_b_id = uuid.uuid4()
    jti = uuid.uuid4().hex

    token = create_access_token(
        subject=str(user_a_id),
        tenant_id=str(tenant_a),
        role="organization_admin",
        jti=jti,
        settings=settings,
    )

    user_a = SimpleNamespace(
        id=user_a_id,
        email="alice@company.ae",
        full_name="Alice",
        email_verified=True,
    )
    user_b_unverified = SimpleNamespace(
        id=user_b_id,
        email="alice@company.ae",
        full_name="Alice B",
        email_verified=False,
    )
    memberships = [
        MembershipLookup(
            tenant_id=tenant_a,
            user_id=user_a_id,
            org_name="Org A",
            org_slug="org-a",
            role_name="organization_admin",
            is_active=True,
        ),
        MembershipLookup(
            tenant_id=tenant_b,
            user_id=user_b_id,
            org_name="Org B",
            org_slug="org-b",
            role_name="organization_admin",
            is_active=True,
        ),
    ]

    mock_repo = MagicMock()
    mock_repo.resolve_active_session_role = AsyncMock(return_value="organization_admin")
    mock_repo.get_user_by_id = AsyncMock(return_value=user_a)
    mock_repo.lookup_memberships_by_email = AsyncMock(return_value=memberships)
    mock_repo.get_user_with_role = AsyncMock(return_value=(user_b_unverified, "organization_admin"))
    mock_repo.create_user_session = AsyncMock()
    mock_repo.record_audit_log = AsyncMock()

    async with app.router.lifespan_context(app):
        app.state.container.database = _mock_db_with_session(MagicMock())
        with (
            patch("app.api.deps.IdentityRepository", return_value=mock_repo),
            patch("app.api.v1.endpoints.auth.IdentityRepository", return_value=mock_repo),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                switch_resp = await client.post(
                    "/api/v1/auth/switch-organization",
                    headers={"Authorization": f"Bearer {token}"},
                    json={"organization_id": str(tenant_b)},
                )
                assert switch_resp.status_code in {401, 403}
