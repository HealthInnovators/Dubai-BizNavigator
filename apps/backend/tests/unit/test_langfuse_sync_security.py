"""Exercise dataset sync through the real application logging processors offline."""

from __future__ import annotations

import logging
from unittest.mock import MagicMock

import pytest
import structlog

from app.core.config import Settings
from app.core.logging import configure_logging
from evals import run_langfuse_evals as runner
from evals.offline import offline_evaluation


class WorkflowReached(RuntimeError):
    """Stop after synchronization, without evaluating or hiding business failures."""


@pytest.fixture
def sync_boundary(monkeypatch: pytest.MonkeyPatch):
    previous = structlog.get_config().copy()

    class Workflow:
        def stream_setup_workflow(self, **kwargs: object):
            raise WorkflowReached

    monkeypatch.setattr(runner, "NemoGuardrailsAdapter", lambda **kwargs: None)
    monkeypatch.setattr(runner, "DubaiBizNavigatorOrchestrator", lambda **kwargs: Workflow())
    # A fresh bound logger uses the actual application processors for each renderer.
    monkeypatch.setattr(runner, "logger", structlog.get_logger("biznavigator.evals.runner"))
    yield
    structlog.configure(**previous)


async def execute(client: MagicMock, *, enabled: bool = True, degraded: bool = False) -> None:
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=enabled)
    obs = MagicMock(client=client if enabled else None, is_degraded=degraded)
    cases = runner.load_dataset(runner.DEFAULT_DATASET_PATH)[:2]
    with offline_evaluation() as attempts:
        with pytest.raises(WorkflowReached):
            await runner._evaluate_cases(cases, cfg, obs, sync_langfuse=True, dry_run=False)
    assert attempts == []


@pytest.mark.parametrize("operation", ["create_dataset", "create_dataset_item"])
@pytest.mark.parametrize("json_logs", [True, False])
async def test_sync_diagnostics_exclude_external_exception(
    operation: str, json_logs: bool, sync_boundary, caplog: pytest.LogCaptureFixture
) -> None:
    configure_logging(json_logs=json_logs)
    caplog.set_level(logging.WARNING, logger="biznavigator.evals.runner")
    markers = [
        "SYNTHETIC_API_CREDENTIAL_20C_8F91",
        "SYNTHETIC_AUTHORIZATION_20C_8F91",
        "SYNTHETIC_DATASET_CONTENT_20C_8F91",
        "synthetic.person.20c@example.invalid",
        "SYNTHETIC_CHAIN_20C_8F91",
    ]
    error = RuntimeError(
        "api_key="
        + markers[0]
        + " Authorization: "
        + markers[1]
        + " response_body="
        + markers[2]
        + " person="
        + markers[3]
    )
    error.__cause__ = ValueError(markers[4])
    client = MagicMock()
    getattr(client, operation).side_effect = error
    await execute(client)
    records = [r for r in caplog.records if r.name == "biznavigator.evals.runner"]
    assert len(records) == 1
    output = caplog.text + str([r.__dict__ for r in records])
    assert all(marker not in output for marker in markers)
    assert "RuntimeError" in output
    event = (
        "langfuse_dataset_create_skipped"
        if operation == "create_dataset"
        else "langfuse_dataset_item_sync_failed"
    )
    assert event in output
    assert all(r.exc_info is None and r.exc_text is None for r in records)
    assert client.create_dataset.call_count == 1
    assert client.create_dataset_item.call_count == (2 if operation == "create_dataset" else 1)


@pytest.mark.parametrize("mode", ["success", "disabled", "degraded"])
async def test_sync_success_and_disabled_contract(mode: str, sync_boundary) -> None:
    client = MagicMock()
    await execute(client, enabled=mode != "disabled", degraded=mode == "degraded")
    assert client.create_dataset.call_count == (1 if mode == "success" else 0)
    assert client.create_dataset_item.call_count == (2 if mode == "success" else 0)
