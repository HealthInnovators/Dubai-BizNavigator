"""Unit tests for SEC-10: restrict /integrations/webhooks/events to PLATFORM_MANAGE."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import ASGITransport, AsyncClient

from app.core.config import Environment, Settings
from app.core.security import create_access_token
from app.main import create_app


def _unit_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        LANGFUSE_ENABLED=False,
        LOG_JSON=False,
    )


def _mock_db() -> MagicMock:
    db = MagicMock()
    session_obj = MagicMock()
    exec_res = MagicMock()
    exec_res.scalars.return_value.all.return_value = []
    session_obj.execute = AsyncMock(return_value=exec_res)

    @asynccontextmanager
    async def _ctx(*_args: object, **_kwargs: object):
        yield session_obj

    db.tenant_session = _ctx
    db.system_session = _ctx
    db.ping = AsyncMock(return_value=False)
    db.dispose = AsyncMock()
    return db


async def test_webhook_events_requires_platform_manage() -> None:
    """Tenant organization_admin/compliance_advisor must receive 403; platform_admin gets 200."""
    settings = _unit_settings()
    app = create_app(settings)

    tenant_id = uuid.uuid4()
    user_id = uuid.uuid4()
    org_admin_tok = create_access_token(
        subject=str(user_id),
        tenant_id=str(tenant_id),
        role="organization_admin",
        jti=uuid.uuid4().hex,
        settings=settings,
    )
    platform_admin_tok = create_access_token(
        subject=str(user_id),
        tenant_id=str(tenant_id),
        role="platform_admin",
        jti=uuid.uuid4().hex,
        settings=settings,
    )

    mock_repo = MagicMock()
    mock_repo.resolve_active_session_role = AsyncMock(
        side_effect=["organization_admin", "platform_admin"]
    )

    async with app.router.lifespan_context(app):
        app.state.container.database = _mock_db()
        with patch("app.api.deps.IdentityRepository", return_value=mock_repo):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                denied = await client.get(
                    "/api/v1/integrations/webhooks/events",
                    headers={"Authorization": f"Bearer {org_admin_tok}"},
                )
                assert denied.status_code == 403

                allowed = await client.get(
                    "/api/v1/integrations/webhooks/events",
                    headers={"Authorization": f"Bearer {platform_admin_tok}"},
                )
                assert allowed.status_code == 200
