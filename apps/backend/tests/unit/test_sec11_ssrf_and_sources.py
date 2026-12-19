"""Regression tests for SEC-11: SSRF protections in regulatory fetch & source registration."""

from __future__ import annotations

import socket
import uuid
from contextlib import asynccontextmanager
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError

from app.agents.controls import CircuitBreaker
from app.core.config import Environment, Settings
from app.core.rbac import SystemRole
from app.core.security import create_access_token
from app.main import create_app
from app.regulatory.tavily_engine import SAMPLE_REGULATORY_CATALOG, regulatory_page_fetch
from app.schemas.regulatory import RegisterSourceRequest


def _non_testing_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.DEVELOPMENT,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        JWT_SECRET_KEY="test-jwt-secret-key-at-least-32-chars-long",
    )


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


def _build_test_app() -> FastAPI:
    settings = Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        JWT_SECRET_KEY="test-jwt-secret-key-at-least-32-chars-long",
    )
    return create_app(settings)


def _auth_header(settings: Settings, role: SystemRole) -> dict[str, str]:
    token = create_access_token(
        subject=str(uuid.uuid4()),
        tenant_id=str(uuid.uuid4()),
        role=role.value,
        jti=uuid.uuid4().hex,
        settings=settings,
    )
    return {"Authorization": f"Bearer {token}"}


def _fake_addrinfo(ip: str) -> list[tuple[Any, ...]]:
    family = socket.AF_INET6 if ":" in ip else socket.AF_INET
    return [(family, socket.SOCK_STREAM, 6, "", (ip, 443))]


async def test_page_fetch_uses_follow_redirects_false_and_blocks_private_ip_redirect(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Redirecting an official portal to an internal IP or external host must be blocked."""
    monkeypatch.setattr("app.regulatory.tavily_engine.SAMPLE_REGULATORY_CATALOG", [])
    settings = _non_testing_settings()

    seen_follow_redirects: list[Any] = []

    class _MockClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            seen_follow_redirects.append(kwargs.get("follow_redirects"))

        async def __aenter__(self) -> _MockClient:
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def get(self, url: str) -> httpx.Response:
            return httpx.Response(
                status_code=302,
                headers={"location": "https://169.254.169.254/latest/meta-data/"},
                request=httpx.Request("GET", url),
            )

    with (
        patch("app.regulatory.tavily_engine.httpx.AsyncClient", _MockClient),
        patch(
            "socket.getaddrinfo",
            return_value=_fake_addrinfo("93.184.216.34"),
        ),
    ):
        result = await regulatory_page_fetch(
            url="https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
            settings=settings,
            circuit_breaker=CircuitBreaker(name="sec11_redirect"),
        )

    assert seen_follow_redirects == [False]
    assert result["fetched"] is False


async def test_page_fetch_blocks_private_resolved_dns_and_caps_redirects_at_3(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """DNS resolving to loopback/private IP is rejected and redirect chains > 3 hops fail."""
    monkeypatch.setattr("app.regulatory.tavily_engine.SAMPLE_REGULATORY_CATALOG", [])
    settings = _non_testing_settings()

    class _OkClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        async def __aenter__(self) -> _OkClient:
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def get(self, url: str) -> httpx.Response:
            return httpx.Response(200, text="<html>ok</html>", request=httpx.Request("GET", url))

    # 1. DNS resolving to private / loopback IP must fail
    with (
        patch("app.regulatory.tavily_engine.httpx.AsyncClient", _OkClient),
        patch(
            "socket.getaddrinfo",
            return_value=_fake_addrinfo("127.0.0.1"),
        ),
    ):
        res_private = await regulatory_page_fetch(
            url="https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
            settings=settings,
            circuit_breaker=CircuitBreaker(name="sec11_private_dns"),
        )
    assert res_private["fetched"] is False

    # 2. >3 redirect hops between official portals must fail
    hop_counter = 0

    class _LoopRedirectClient:
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            pass

        async def __aenter__(self) -> _LoopRedirectClient:
            return self

        async def __aexit__(self, *args: Any) -> None:
            return None

        async def get(self, url: str) -> httpx.Response:
            nonlocal hop_counter
            hop_counter += 1
            return httpx.Response(
                302,
                headers={"location": f"https://www.dubaidet.gov.ae/hop-{hop_counter}"},
                request=httpx.Request("GET", url),
            )

    with (
        patch("app.regulatory.tavily_engine.httpx.AsyncClient", _LoopRedirectClient),
        patch(
            "socket.getaddrinfo",
            return_value=_fake_addrinfo("93.184.216.34"),
        ),
    ):
        res_hops = await regulatory_page_fetch(
            url="https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
            settings=settings,
            circuit_breaker=CircuitBreaker(name="sec11_hops"),
        )
    assert res_hops["fetched"] is False
    # Initial GET + max 3 redirect hops = at most 4 GETs before aborting
    assert hop_counter <= 4


async def test_sample_catalog_match_rejects_substring_spoofing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Line ~458 fallback must match hostnames, not URL substrings like `u.ae` inside other URLs."""
    spoofed_catalog = [
        *SAMPLE_REGULATORY_CATALOG[:0],
        {
            "source_key": "spoofed_entry",
            "authority": "Attacker",
            "jurisdiction": "External",
            "title": "Spoofed entry containing domain substring in path",
            "url": "https://evil.example/redirect?target=dubaidet.gov.ae",
            "summary": "SHOULD NEVER MATCH BY SUBSTRING",
        },
    ]
    monkeypatch.setattr("app.regulatory.tavily_engine.SAMPLE_REGULATORY_CATALOG", spoofed_catalog)
    settings = Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
    )
    res = await regulatory_page_fetch(
        url="https://www.dubaidet.gov.ae/en/nonexistent-page",
        settings=settings,
        circuit_breaker=CircuitBreaker(name="sec11_catalog"),
    )
    assert res.get("title") != "Spoofed entry containing domain substring in path"
    assert "SHOULD NEVER MATCH BY SUBSTRING" not in res.get("content", "")


def test_register_source_request_validates_https_domain_and_official_allowlist() -> None:
    """RegisterSourceRequest must require https, no IP literals, domain match, and official allowlist."""
    # Non-HTTPS rejected
    with pytest.raises(ValidationError):
        RegisterSourceRequest(
            source_key="bad_http",
            authority="Dubai DET",
            jurisdiction="Dubai Mainland",
            base_url="http://www.dubaidet.gov.ae/",
            domain="dubaidet.gov.ae",
        )

    # Hostname mismatch with domain rejected
    with pytest.raises(ValidationError):
        RegisterSourceRequest(
            source_key="bad_mismatch",
            authority="Dubai DET",
            jurisdiction="Dubai Mainland",
            base_url="https://169.254.169.254/latest/meta-data/",
            domain="dubaidet.gov.ae",
        )

    # Non-official domain rejected even if domain matches base_url
    with pytest.raises(ValidationError):
        RegisterSourceRequest(
            source_key="bad_unofficial",
            authority="Attacker",
            jurisdiction="External",
            base_url="https://attacker-internal.local/",
            domain="attacker-internal.local",
        )


async def test_post_regulatory_sources_requires_platform_manage() -> None:
    """POST /api/v1/regulatory/sources must forbid compliance_advisor / org_admin (require PLATFORM_MANAGE)."""
    app = _build_test_app()
    mock_repo = MagicMock()
    mock_repo.resolve_active_session_role = AsyncMock(
        side_effect=["compliance_advisor", "organization_admin", "platform_admin"]
    )
    async with app.router.lifespan_context(app):
        app.state.container.database = _mock_db()
        settings = app.state.container.settings
        advisor_headers = _auth_header(settings, SystemRole.COMPLIANCE_ADVISOR)
        org_admin_headers = _auth_header(settings, SystemRole.ORGANIZATION_ADMIN)
        platform_headers = _auth_header(settings, SystemRole.PLATFORM_ADMIN)
        payload = {
            "source_key": "valid_tax_override",
            "authority": "UAE FTA",
            "jurisdiction": "UAE Federal",
            "base_url": "https://tax.gov.ae/",
            "domain": "tax.gov.ae",
        }
        with (
            patch("app.api.deps.IdentityRepository", return_value=mock_repo),
            patch(
                "app.api.v1.endpoints.regulatory.RegulatoryMonitoringService.sync_registry_to_database",
                new=AsyncMock(),
            ),
        ):
            transport = ASGITransport(app=app)
            async with AsyncClient(transport=transport, base_url="http://test") as client:
                r1 = await client.post(
                    "/api/v1/regulatory/sources", headers=advisor_headers, json=payload
                )
                assert r1.status_code == 403
                r2 = await client.post(
                    "/api/v1/regulatory/sources", headers=org_admin_headers, json=payload
                )
                assert r2.status_code == 403
                r3 = await client.post(
                    "/api/v1/regulatory/sources", headers=platform_headers, json=payload
                )
                assert r3.status_code == 201
