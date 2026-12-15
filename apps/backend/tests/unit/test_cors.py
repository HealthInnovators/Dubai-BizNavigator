"""Exercise the application's actual browser policy in memory, without its DB lifespan."""

from __future__ import annotations

import secrets

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError

from app.core.config import Environment, Settings
from app.main import create_app

ORIGIN = "https://client.invalid"


@pytest.fixture(scope="module")
def client() -> TestClient:
    return TestClient(
        create_app(Settings(ENVIRONMENT=Environment.TESTING, BACKEND_CORS_ORIGINS=[ORIGIN]))
    )


@pytest.mark.parametrize(("origin", "allowed"), [(ORIGIN, True), ("https://other.invalid", False)])
def test_origin_credentials(client: TestClient, origin: str, allowed: bool) -> None:
    response = client.get("/missing", headers={"Origin": origin, "Cookie": "synthetic=test"})
    assert response.status_code == 404
    assert response.headers.get("access-control-allow-origin") == (origin if allowed else None)
    if allowed:
        assert response.headers["access-control-allow-credentials"] == "true"
        assert "Content-Disposition" in response.headers["access-control-expose-headers"]


@pytest.mark.parametrize(
    ("method", "headers", "status"),
    [
        ("GET", "Authorization", 200),
        ("POST", "Authorization, Content-Type, Accept, Last-Event-ID", 200),
        ("PUT", "Content-Type", 200),
        ("PATCH", "Authorization, X-Trace-ID", 200),
        ("DELETE", "Authorization", 200),
        ("TRACE", "Authorization", 400),
        ("POST", "X-Unlisted", 400),
    ],
)
def test_preflight(client: TestClient, method: str, headers: str, status: int) -> None:
    response = client.options(
        "/api/v1/workflows/jobs/demo/stream",
        headers={
            "Origin": ORIGIN,
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": headers,
        },
    )
    assert response.status_code == status
    assert response.headers["access-control-allow-origin"] == ORIGIN


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "null",
        "https://*.invalid",
        "https://user@site.invalid",
        "https://site.invalid/path",
        "https://site.invalid:65536",
    ],
)
def test_invalid_origin(origin: str) -> None:
    with pytest.raises(ValidationError):
        Settings(BACKEND_CORS_ORIGINS=[origin])


@pytest.mark.parametrize(
    "environment", [Environment.DEVELOPMENT, Environment.STAGING, Environment.PRODUCTION]
)
def test_origins_from_environment(
    environment: Environment, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("BACKEND_CORS_ORIGINS", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://role@db.invalid/app")
    monkeypatch.setenv("MIGRATION_DATABASE_URL", "postgresql+psycopg://admin@db.invalid/app")

    def settings() -> Settings:
        return Settings(
            _env_file=None,
            ENVIRONMENT=environment,
            JWT_SECRET_KEY=SecretStr(secrets.token_urlsafe(48)),
        )

    expected = (
        ["http://localhost:3000", "http://127.0.0.1:3000"]
        if environment == Environment.DEVELOPMENT
        else []
    )
    assert settings().BACKEND_CORS_ORIGINS == expected
    monkeypatch.setenv("BACKEND_CORS_ORIGINS", ORIGIN)
    assert settings().BACKEND_CORS_ORIGINS == [ORIGIN]
