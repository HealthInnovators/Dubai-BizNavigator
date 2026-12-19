"""Unit tests verifying independent async background execution engine & SSE bus."""

from __future__ import annotations

import asyncio
import json
from unittest.mock import patch

from app.core.config import Settings
from app.observability.langfuse_client import LangfuseObservabilityService
from app.schemas.common import JobStatus
from app.workflows.engine import AgentExecutionEngine
from app.workflows.events import WorkflowEventBus


async def test_async_job_executes_and_streams_events(test_settings: Settings) -> None:
    """Job runs asynchronously in background and publishes SSE completion event."""
    bus = WorkflowEventBus()
    obs = LangfuseObservabilityService(settings=test_settings)
    engine = AgentExecutionEngine(
        settings=test_settings,
        event_bus=bus,
        observability=obs,
    )

    state = await engine.submit_job(
        tenant_id="tenant-a",
        session_id="sess-001",
        workflow_type="foundation_diagnostic",
        input_payload={"check": "ok"},
    )

    collected = []
    async for event in bus.subscribe(state.job_id, replay_existing=True):
        collected.append(event)

    assert any(evt.event_type == "execution_status" for evt in collected)
    assert collected[-1].event_type == "stream_complete"
    assert state.status == JobStatus.COMPLETED

    # Verify tenant scoping prevents cross-tenant visibility
    assert engine.get_job(tenant_id="tenant-a", job_id=state.job_id) is state
    assert engine.get_job(tenant_id="tenant-b", job_id=state.job_id) is None

    await asyncio.sleep(0)
    await engine.shutdown()


async def test_workflow_step_failure_emits_workflow_failed_without_secret_leak(
    test_settings: Settings,
) -> None:
    """When a workflow step raises, SSE emits workflow_failed with error category only."""
    bus = WorkflowEventBus()
    obs = LangfuseObservabilityService(settings=test_settings)
    engine = AgentExecutionEngine(
        settings=test_settings,
        event_bus=bus,
        observability=obs,
    )

    async def _failing_step(*_args: object, **_kwargs: object) -> object:
        raise RuntimeError(
            "secret_token=sk-ant-api03-XYZ9876543210\nTraceback (most recent call last)"
        )

    with patch(
        "app.workflows.setup_graph.execute_licensing_strategist",
        side_effect=_failing_step,
    ):
        state = await engine.submit_job(
            tenant_id="tenant-a",
            session_id="sess-fail-001",
            workflow_type="dubai_company_setup",
            input_payload={
                "company_name": "FailCo",
                "industry_sector": "B2B SaaS",
            },
        )
        collected = []
        async for event in bus.subscribe(state.job_id, replay_existing=True):
            collected.append(event)

    assert state.status == JobStatus.FAILED
    assert all(evt.event_type != "stream_complete" for evt in collected)
    failed_events = [evt for evt in collected if evt.event_type == "workflow_failed"]
    assert len(failed_events) == 1
    failed = failed_events[0]
    assert failed.status == JobStatus.FAILED
    assert failed.data.get("error_category")
    serialized = json.dumps(failed.model_dump(mode="json"))
    assert "secret_token" not in serialized
    assert "sk-ant" not in serialized
    assert "Traceback" not in serialized
    assert "secret_token" not in state.message

    await asyncio.sleep(0)
    await engine.shutdown()


async def test_runner_timeout_emits_workflow_failed_category_only(
    test_settings: Settings,
) -> None:
    """When a background runner raises directly, SSE emits workflow_failed without leaking raw message."""
    bus = WorkflowEventBus()
    obs = LangfuseObservabilityService(settings=test_settings)
    engine = AgentExecutionEngine(
        settings=test_settings,
        event_bus=bus,
        observability=obs,
    )

    async def _failing_runner(_state: object, _bus: object) -> None:
        raise TimeoutError("postgres://user:supersecret@db:5432/app timed out")

    state = await engine.submit_job(
        tenant_id="tenant-a",
        session_id="sess-timeout-001",
        workflow_type="foundation_diagnostic",
        input_payload={},
        runner=_failing_runner,
    )
    collected = []
    async for event in bus.subscribe(state.job_id, replay_existing=True):
        collected.append(event)

    assert state.status == JobStatus.FAILED
    assert collected[-1].event_type == "workflow_failed"
    assert collected[-1].data.get("error_category") == "timeout"
    assert "supersecret" not in collected[-1].message
    assert "supersecret" not in state.message

    await asyncio.sleep(0)
    await engine.shutdown()
