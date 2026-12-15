"""Unit tests verifying centralized Pydantic Settings across all environments."""

from __future__ import annotations

import os
import secrets
from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Environment, Settings
from app.core.security import create_access_token, decode_access_token


def test_supported_environments() -> None:
    """Local environments can initialize with development credentials."""
    for env in (
        Environment.DEVELOPMENT,
        Environment.TESTING,
    ):
        cfg = Settings(ENVIRONMENT=env)
        assert cfg.ENVIRONMENT == env
        assert cfg.LANGSMITH_TRACING == "false"
        assert cfg.LANGSMITH_OTEL_ENABLED == "false"
        assert os.environ["LANGSMITH_TRACING"] == "false"
        assert os.environ["LANGSMITH_OTEL_ENABLED"] == "false"


@pytest.fixture
def deployment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("ENVIRONMENT", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", secrets.token_urlsafe(64))
    for field in ("DATABASE_URL", "MIGRATION_DATABASE_URL"):
        monkeypatch.setenv(field, "postgresql+psycopg://role@db.invalid/app?passfile=/run/dbpass")


@pytest.mark.parametrize("env", [Environment.STAGING, Environment.PRODUCTION])
def test_deployment_defaults(
    deployment: None, monkeypatch: pytest.MonkeyPatch, env: Environment
) -> None:
    for field in ("JWT_SECRET_KEY", "DATABASE_URL", "MIGRATION_DATABASE_URL"):
        monkeypatch.delenv(field)
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(ENVIRONMENT=env)


@pytest.mark.parametrize("key", ["", "   ", "short", "replace-with-32-char-random-secret"])
def test_invalid_key(deployment: None, key: str) -> None:
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(JWT_SECRET_KEY=SecretStr(key))


@pytest.mark.parametrize(("algorithm", "size"), [("HS256", 32), ("HS384", 48), ("HS512", 64)])
def test_algorithm_key_size(deployment: None, algorithm: str, size: int) -> None:
    key = secrets.token_hex(size)[:size]
    settings = Settings(JWT_ALGORITHM=algorithm, JWT_SECRET_KEY=SecretStr(key))
    token = create_access_token(
        subject="user", tenant_id="tenant", role="founder", jti="session", settings=settings
    )
    assert decode_access_token(token, settings).jti == "session"
    with pytest.raises(ValidationError, match="JWT_SECRET_KEY"):
        Settings(JWT_ALGORITHM=algorithm, JWT_SECRET_KEY=SecretStr(key[1:]))


def test_unsupported_algorithm(deployment: None) -> None:
    with pytest.raises(ValidationError, match="JWT_ALGORITHM"):
        Settings(JWT_ALGORITHM="none")


@pytest.mark.parametrize("field", ["DATABASE_URL", "MIGRATION_DATABASE_URL"])
@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "invalid-synthetic-marker",
        "sqlite:///synthetic",
        "postgresql+psycopg://role:synthetic-marker@db.invalid:bad/app",
        "postgresql+psycopg://role@db.invalid/app?password=post%67res",
        "postgresql+psycopg://role:dbn_app_dev_secret@db.invalid/app",
    ],
)
def test_invalid_database_credentials(
    deployment: None, monkeypatch: pytest.MonkeyPatch, field: str, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv(field)
    else:
        monkeypatch.setenv(field, value)
    with pytest.raises(ValidationError, match=field) as exc:
        Settings()
    for diagnostic in (str(exc.value), repr(exc.value.errors()), exc.value.json()):
        assert "synthetic-marker" not in diagnostic
        assert os.environ["JWT_SECRET_KEY"] not in diagnostic


def test_cors_comma_string_parsing() -> None:
    """Verify CORS origins accept comma-separated env strings."""
    cfg = Settings(BACKEND_CORS_ORIGINS="https://app.example.com, http://localhost:3000")  # type: ignore[arg-type]
    assert cfg.BACKEND_CORS_ORIGINS == [
        "https://app.example.com",
        "http://localhost:3000",
    ]


def test_psycopg_dsn_normalization() -> None:
    """Verify libpq DSN conversion helper."""
    cfg = Settings(DATABASE_URL="postgresql+psycopg://postgres:postgres@db:5432/dubai_biznavigator")
    assert cfg.psycopg_dsn == "postgresql://postgres:postgres@db:5432/dubai_biznavigator"
