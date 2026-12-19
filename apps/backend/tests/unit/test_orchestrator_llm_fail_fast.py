"""Unit tests verifying orchestrator fails fast without LLM credentials outside testing."""

from __future__ import annotations

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel

from app.agents.orchestrator import _resolve_chat_model
from app.core.config import Environment, Settings


def test_resolve_chat_model_uses_fake_only_in_testing() -> None:
    """Testing environment falls back to GenericFakeChatModel when API key is absent."""
    testing_settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False)
    model = _resolve_chat_model(testing_settings)
    assert isinstance(model, GenericFakeChatModel)


def test_resolve_chat_model_fails_fast_outside_testing_without_key() -> None:
    """Development, staging, and production must fail fast when no LLM API key is configured."""
    for env, extra in (
        (Environment.DEVELOPMENT, {}),
        (Environment.STAGING, {"JWT_SECRET_KEY": "a" * 32}),
        (Environment.PRODUCTION, {"JWT_SECRET_KEY": "a" * 32}),
    ):
        cfg = Settings(
            ENVIRONMENT=env,
            LANGFUSE_ENABLED=False,
            LLM_PROVIDER="anthropic",
            ANTHROPIC_API_KEY="",  # type: ignore[arg-type]
            **extra,  # type: ignore[arg-type]
        )
        with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
            _resolve_chat_model(cfg)

        cfg_openai = Settings(
            ENVIRONMENT=env,
            LANGFUSE_ENABLED=False,
            LLM_PROVIDER="openai",
            OPENAI_API_KEY="",  # type: ignore[arg-type]
            **extra,  # type: ignore[arg-type]
        )
        with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
            _resolve_chat_model(cfg_openai)
