"""Unit tests verifying centralized Pydantic Settings across all environments."""

from __future__ import annotations

import os

from app.core.config import Environment, Settings


def test_supported_environments(monkeypatch: object) -> None:
    """Verify development, testing, staging, and production modes initialize cleanly."""
    for env in (
        Environment.DEVELOPMENT,
        Environment.TESTING,
        Environment.STAGING,
        Environment.PRODUCTION,
    ):
        cfg = Settings(ENVIRONMENT=env)
        assert cfg.ENVIRONMENT == env
        assert cfg.LANGSMITH_TRACING == "false"
        assert cfg.LANGSMITH_OTEL_ENABLED == "false"
        assert os.environ["LANGSMITH_TRACING"] == "false"
        assert os.environ["LANGSMITH_OTEL_ENABLED"] == "false"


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
