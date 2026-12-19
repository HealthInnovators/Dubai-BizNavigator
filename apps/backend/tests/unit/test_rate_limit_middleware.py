"""Unit tests for Redis-backed rate limiting middleware."""

from __future__ import annotations

import uuid
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

from httpx import ASGITransport, AsyncClient
from redis.exceptions import RedisError

from app.core.config import Environment, Settings
from app.core.rbac import SystemRole
from app.core.security import create_access_token
from app.main import create_app


class _FakeAsyncRedis:
    """Minimal async Redis double implementing INCR / EXPIRE / ACLOSE."""

    def __init__(self) -> None:
        self.counts: dict[str, int] = {}
        self.expirations: dict[str, int] = {}

    async def incr(self, key: str) -> int:
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    async def expire(self, key: str, seconds: int) -> bool:
        self.expirations[key] = seconds
        return True

    async def aclose(self) -> None:
        return None


class _FailingAsyncRedis:
    """Fake Redis simulating connection loss."""

    async def incr(self, key: str) -> int:
        raise RedisError("connection refused")

    async def expire(self, key: str, seconds: int) -> bool:
        raise RedisError("connection refused")

    async def aclose(self) -> None:
        return None


def _mock_db() -> MagicMock:
    db = MagicMock()
    session_obj = MagicMock()

    @asynccontextmanager
    async def _ctx(*_args: object, **_kwargs: object) -> Any:
        yield session_obj

    db.tenant_session = _ctx
    db.system_session = _ctx
    db.ping = AsyncMock(return_value=False)
    db.dispose = AsyncMock()
    return db


async def test_rate_limiter_enforces_default_auth_and_workflow_tiers() -> None:
    """Middleware enforces RATE_LIMIT_REQUESTS_PER_MINUTE with stricter caps on /auth/* and POST /workflows/jobs."""
    fake_redis = _FakeAsyncRedis()
    settings = Settings(
        ENVIRONMENT=Environment.TESTING,
        LANGFUSE_ENABLED=False,
        LOG_JSON=False,
        RATE_LIMIT_REQUESTS_PER_MINUTE=12,
    )
    app = create_app(settings)

    async with app.router.lifespan_context(app):
        app.state.container.database = _mock_db()
        app.state.rate_limiter._redis = fake_redis  # type: ignore[attr-defined]

        token = create_access_token(
            subject=str(uuid.uuid4()),
            tenant_id=str(uuid.uuid4()),
            role=SystemRole.FOUNDER.value,
            jti=uuid.uuid4().hex,
            settings=settings,
        )
        headers = {"Authorization": f"Bearer {token}"}
        mock_repo = MagicMock()
        mock_repo.resolve_active_session_role = AsyncMock(return_value=SystemRole.FOUNDER.value)

        with (
            patch("app.api.deps.IdentityRepository", return_value=mock_repo),
            patch(
                "app.services.execution_service.ExecutionService.list_workflow_jobs",
                new=AsyncMock(return_value=[]),
            ),
            patch(
                "app.services.execution_service.ExecutionService.enqueue_workflow",
                new=AsyncMock(
                    return_value={
                        "job_id": "job-1",
                        "tenant_id": str(uuid.uuid4()),
                        "session_id": "sess-001",
                        "workflow_type": "foundation_diagnostic",
                        "status": "queued",
                        "message": "queued",
                        "created_at": "2026-01-01T00:00:00Z",
                        "updated_at": "2026-01-01T00:00:00Z",
                    }
                ),
            ),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                # Stricter tier on /auth/* -> 12 // 3 = 4 allowed, 5th returns 429
                for _ in range(4):
                    resp = await client.post("/api/v1/auth/verify-email", json={"token": "bad"})
                    assert resp.status_code != 429
                auth_blocked = await client.post(
                    "/api/v1/auth/verify-email", json={"token": "bad"}
                )
                assert auth_blocked.status_code == 429
                assert "Retry-After" in auth_blocked.headers

                # Stricter tier on workflow creation (POST /workflows/jobs) -> 12 // 6 = 2 allowed
                for _ in range(2):
                    wf_ok = await client.post(
                        "/api/v1/workflows/jobs",
                        headers=headers,
                        json={
                            "session_id": "sess-001",
                            "workflow_type": "foundation_diagnostic",
                            "input_payload": {},
                        },
                    )
                    assert wf_ok.status_code == 202
                wf_blocked = await client.post(
                    "/api/v1/workflows/jobs",
                    headers=headers,
                    json={
                        "session_id": "sess-001",
                        "workflow_type": "foundation_diagnostic",
                        "input_payload": {},
                    },
                )
                assert wf_blocked.status_code == 429

                # Default tier (GET /workflows/jobs) allows full 12/min before 13th returns 429
                for _ in range(12):
                    r_ok = await client.get("/api/v1/workflows/jobs", headers=headers)
                    assert r_ok.status_code == 200
                r_blocked = await client.get("/api/v1/workflows/jobs", headers=headers)
                assert r_blocked.status_code == 429

                # Health probes remain exempt
                health = await client.get("/health")
                assert health.status_code == 200


async def test_rate_limiter_fails_open_when_redis_unavailable() -> None:
    """Requests must succeed when Redis is unreachable (logged warning, no 500)."""
    settings = Settings(
        ENVIRONMENT=Environment.TESTING,
        LANGFUSE_ENABLED=False,
        LOG_JSON=False,
        RATE_LIMIT_REQUESTS_PER_MINUTE=5,
    )
    app = create_app(settings)

    async with app.router.lifespan_context(app):
        app.state.container.database = _mock_db()
        app.state.rate_limiter._redis = _FailingAsyncRedis()  # type: ignore[attr-defined]
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            resp = await client.post("/api/v1/auth/verify-email", json={"token": "bad"})
            assert resp.status_code != 500
            assert resp.status_code != 429
