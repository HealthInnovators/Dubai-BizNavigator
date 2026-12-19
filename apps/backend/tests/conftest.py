"""Shared pytest fixtures for Phase 1 & Phase 2 database and API tests."""

from __future__ import annotations

import asyncio
import os
import sys

import pytest

from app.core.config import Environment, Settings

# The Redis rate limiter is shared across the whole test run; keep it out of the way.
os.environ.setdefault("RATE_LIMIT_REQUESTS_PER_MINUTE", "100000")


@pytest.fixture(scope="session")
def event_loop_policy() -> asyncio.AbstractEventLoopPolicy:
    """Use SelectorEventLoop on Windows so psycopg3 async pools operate reliably."""
    if sys.platform == "win32":
        return asyncio.WindowsSelectorEventLoopPolicy()
    return asyncio.DefaultEventLoopPolicy()


@pytest.fixture
def test_settings() -> Settings:
    """Return isolated testing configuration connected to dbn_app (RLS enforced)."""
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        LANGFUSE_ENABLED=False,
        LOG_JSON=False,
        DATABASE_URL=(
            "postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test"
        ),
        MIGRATION_DATABASE_URL=(
            "postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test"
        ),
    )
