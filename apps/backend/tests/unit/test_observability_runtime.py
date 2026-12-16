"""SDK-boundary fakes exercise actual application lifecycle and error behavior."""

from __future__ import annotations

import re
from contextlib import nullcontext
from unittest.mock import MagicMock

import pytest

from app.core.config import Settings
from app.observability.langfuse_client import LangfuseObservabilityService


def config(**values: object) -> Settings:
    return Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=True, **values)


async def test_disabled_client_never_used() -> None:
    client = MagicMock()
    svc = LangfuseObservabilityService(
        Settings(_env_file=None, LANGFUSE_ENABLED=False), client=client
    )
    with svc.tenant_trace_context(tenant_id="tenant", session_id="session"):
        with svc.observe_component(name="synthetic"):
            pass
    svc.record_score(trace_id="synthetic", name="score", value=1)
    assert not svc.auth_check()
    assert svc.get_langchain_callback_handler() is None
    await svc.shutdown()
    assert not client.mock_calls


def test_body_exception_not_swallowed_or_reyielded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.observability.langfuse_client.propagate_attributes", lambda **kwargs: nullcontext()
    )
    svc = LangfuseObservabilityService(config(), client=MagicMock())
    with pytest.raises(ValueError, match="synthetic-body"):
        with svc.tenant_trace_context(tenant_id="tenant", session_id="session"):
            raise ValueError("synthetic-body")
    assert not svc.is_degraded


@pytest.mark.parametrize("boundary", ["propagate", "observation"])
def test_failed_context_entry_degrades_once(monkeypatch: pytest.MonkeyPatch, boundary: str) -> None:
    broken = MagicMock()
    broken.__enter__.side_effect = RuntimeError("synthetic-private-marker")
    client = MagicMock()
    if boundary == "propagate":
        monkeypatch.setattr(
            "app.observability.langfuse_client.propagate_attributes", lambda **kwargs: broken
        )
    else:
        client.start_as_current_observation.return_value = broken
    svc = LangfuseObservabilityService(config(), client=client)
    count = 0
    with (
        svc.tenant_trace_context(tenant_id="tenant", session_id="session")
        if boundary == "propagate"
        else svc.observe_component(name="test")
    ):
        count += 1
    assert count == 1
    assert svc.is_degraded


def test_metadata_masking_and_trace_score_link(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        "app.observability.langfuse_client.propagate_attributes", lambda **kwargs: nullcontext()
    )
    client = MagicMock()
    svc = LangfuseObservabilityService(config(), client=client)
    expected = svc.workflow_trace_id("tenant", "session")
    assert re.fullmatch(r"[0-9a-f]{32}", expected)
    assert expected != svc.workflow_trace_id("another-tenant", "session")
    with svc.tenant_trace_context(
        tenant_id="tenant", session_id="session", metadata={"raw_kyc": "synthetic"}
    ) as context:
        assert "raw_kyc" not in context["metadata"]
        with svc.observe_component(name="root", input_summary={"passport_number": "N12345678"}):
            with svc.observe_component(name="child"):
                pass
    root, child = client.start_as_current_observation.call_args_list
    assert root.kwargs["trace_context"]["trace_id"] == expected
    assert "N12345678" not in str(root.kwargs)
    assert "trace_context" not in child.kwargs
    svc.record_score(trace_id=expected, name="score", value=1)
    assert client.create_score.call_args.kwargs["trace_id"] == expected


async def test_init_owned_shutdown_and_missing_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    client = MagicMock()
    factory = MagicMock(return_value=client)
    monkeypatch.setattr("app.observability.langfuse_client.Langfuse", factory)
    svc = LangfuseObservabilityService(
        config(LANGFUSE_PUBLIC_KEY="synthetic-public", LANGFUSE_SECRET_KEY="synthetic-secret")
    )
    assert callable(factory.call_args.kwargs["mask"])
    await svc.shutdown()
    client.shutdown.assert_called_once()
    missing = LangfuseObservabilityService(
        config(LANGFUSE_PUBLIC_KEY="synthetic-public", LANGFUSE_SECRET_KEY="")
    )
    assert missing.is_degraded and missing.client is None
    assert factory.call_count == 1


async def test_external_failures_are_sanitized(caplog: pytest.LogCaptureFixture) -> None:
    client = MagicMock()
    client.flush.side_effect = RuntimeError("synthetic-private-marker")
    svc = LangfuseObservabilityService(config(), client=client)
    await svc.flush()
    assert svc.is_degraded
    assert "synthetic-private-marker" not in caplog.text


@pytest.mark.parametrize("boundary", ["propagate", "observation"])
@pytest.mark.parametrize("body_error", [False, True])
def test_sdk_exit_failure_does_not_replace_body_error(
    boundary: str, body_error: bool, monkeypatch: pytest.MonkeyPatch
) -> None:
    broken = MagicMock()
    broken.__exit__.side_effect = RuntimeError("synthetic-sdk-exit")
    client = MagicMock()
    if boundary == "propagate":
        monkeypatch.setattr(
            "app.observability.langfuse_client.propagate_attributes", lambda **kwargs: broken
        )
    else:
        client.start_as_current_observation.return_value = broken
    svc = LangfuseObservabilityService(config(), client=client)

    def run() -> None:
        with (
            svc.tenant_trace_context(tenant_id="tenant", session_id="session")
            if boundary == "propagate"
            else svc.observe_component(name="test")
        ):
            if body_error:
                raise ValueError("synthetic-body-original")

    if body_error:
        with pytest.raises(ValueError, match="synthetic-body-original"):
            run()
    else:
        run()
    assert svc.is_degraded
