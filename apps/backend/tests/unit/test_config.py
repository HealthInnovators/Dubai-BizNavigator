"""Unit tests verifying centralized Pydantic Settings across all environments."""

from __future__ import annotations

import os

import pytest
from pydantic import ValidationError

from app.core.config import Environment, Settings

_STRONG_TEST_JWT = "x" * 32


def test_supported_environments(monkeypatch: object) -> None:
    """Verify development, testing, staging, and production modes initialize cleanly."""
    for env in (
        Environment.DEVELOPMENT,
        Environment.TESTING,
        Environment.STAGING,
        Environment.PRODUCTION,
    ):
        kwargs: dict[str, object] = {"ENVIRONMENT": env}
        if env in (Environment.STAGING, Environment.PRODUCTION):
            kwargs["JWT_SECRET_KEY"] = _STRONG_TEST_JWT
        cfg = Settings(**kwargs)  # type: ignore[arg-type]
        assert cfg.ENVIRONMENT == env
        assert cfg.LANGSMITH_TRACING == "false"
        assert cfg.LANGSMITH_OTEL_ENABLED == "false"
        assert os.environ["LANGSMITH_TRACING"] == "false"
        assert os.environ["LANGSMITH_OTEL_ENABLED"] == "false"


def test_non_dev_refuses_default_or_short_jwt_secret() -> None:
    """Staging and production must fail startup with default or <32-char JWT_SECRET_KEY."""
    for env in (Environment.STAGING, Environment.PRODUCTION):
        with pytest.raises((ValueError, ValidationError)):
            Settings(ENVIRONMENT=env)
        with pytest.raises((ValueError, ValidationError)):
            Settings(ENVIRONMENT=env, JWT_SECRET_KEY="short-secret-key")  # type: ignore[arg-type]

    # Development and testing keep working with default for local/test workflows
    assert Settings(ENVIRONMENT=Environment.DEVELOPMENT).ENVIRONMENT == Environment.DEVELOPMENT
    assert Settings(ENVIRONMENT=Environment.TESTING).ENVIRONMENT == Environment.TESTING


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
