"""Unit tests verifying independent async background execution engine & SSE bus."""

from __future__ import annotations

import asyncio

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
