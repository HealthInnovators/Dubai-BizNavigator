"""Independent async workflow execution engine decoupled from FastAPI HTTP handling."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from langgraph.checkpoint.memory import MemorySaver

from app.agents.orchestrator import (
    DubaiBizNavigatorOrchestrator,
    classify_workflow_error_category,
)
from app.core.config import Settings
from app.core.logging import get_logger
from app.guardrails.port import GuardrailsPort
from app.memory.mem0_service import Mem0MemoryService
from app.observability.langfuse_client import LangfuseObservabilityService
from app.schemas.common import JobStatus, StreamEventSchema
from app.workflows.events import WorkflowEventBus

logger = get_logger("biznavigator.workflows.engine")

WorkflowRunnerFn = Callable[
    ["WorkflowJobState", WorkflowEventBus],
    Awaitable[None],
]


@dataclass
class WorkflowJobState:
    """In-flight execution descriptor for a background workflow job."""

    job_id: str
    tenant_id: str
    session_id: str
    workflow_type: str
    status: JobStatus = JobStatus.QUEUED
    trace_id: str | None = None
    input_payload: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    updated_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    message: str = "Workflow job queued"


class AgentExecutionEngine:
    """Decoupled background execution engine managing async workflow tasks and Langfuse spans."""

    def __init__(
        self,
        *,
        settings: Settings,
        event_bus: WorkflowEventBus,
        observability: LangfuseObservabilityService,
        memory_service: Mem0MemoryService | None = None,
        guardrails: GuardrailsPort | None = None,
        checkpointer: Any | None = None,
    ) -> None:
        self._settings = settings
        self._event_bus = event_bus
        self._observability = observability
        # Phase 1 initializes local MemorySaver fallback; Phase 2 wires AsyncPostgresSaver pool.
        self._checkpointer = checkpointer or MemorySaver()
        self._orchestrator = DubaiBizNavigatorOrchestrator(
            settings=settings,
            observability=observability,
            memory_service=memory_service,
            guardrails=guardrails,
            checkpointer=self._checkpointer,
        )
        self._jobs: dict[str, WorkflowJobState] = {}
        self._tasks: dict[str, asyncio.Task[None]] = {}

    @property
    def orchestrator(self) -> DubaiBizNavigatorOrchestrator:
        """Return the multi-agent DeepAgents & LangGraph orchestrator."""
        return self._orchestrator

    @property
    def checkpointer(self) -> Any:
        """Return currently active checkpointer instance."""
        return self._checkpointer

    def set_checkpointer(self, checkpointer: Any) -> None:
        """Attach durable PostgreSQL checkpointer during application startup."""
        self._checkpointer = checkpointer
        self._orchestrator.set_checkpointer(checkpointer)

    @property
    def thread_prefix(self) -> str:
        """Prefix used to namespace LangGraph checkpointer thread IDs by tenant."""
        return "tenant"

    def build_thread_id(self, tenant_id: str, session_id: str) -> str:
        """Construct tenant-isolated LangGraph checkpointer thread ID."""
        return f"{tenant_id}:{session_id}"

    async def submit_job(
        self,
        *,
        tenant_id: str,
        session_id: str,
        workflow_type: str,
        input_payload: dict[str, Any],
        runner: WorkflowRunnerFn | None = None,
    ) -> WorkflowJobState:
        """Create a job record and schedule independent async background execution."""
        job_id = f"job_{uuid.uuid4().hex[:12]}"
        trace_id = f"trace_{uuid.uuid4().hex[:16]}"
        state = WorkflowJobState(
            job_id=job_id,
            tenant_id=tenant_id,
            session_id=session_id,
            workflow_type=workflow_type,
            status=JobStatus.QUEUED,
            trace_id=trace_id,
            input_payload=input_payload,
            message="Job queued for asynchronous execution.",
        )
        self._jobs[job_id] = state

        target_runner = runner or (
            self._orchestrator_runner
            if workflow_type == "dubai_company_setup"
            else self._default_foundation_runner
        )
        task = asyncio.create_task(
            self._execute_guarded(state, target_runner),
            name=f"workflow-{job_id}",
        )
        self._tasks[job_id] = task
        task.add_done_callback(lambda _t: self._tasks.pop(job_id, None))
        return state

    def get_job(self, *, tenant_id: str, job_id: str) -> WorkflowJobState | None:
        """Retrieve a job strictly scoped to `tenant_id`."""
        state = self._jobs.get(job_id)
        if state is None or state.tenant_id != tenant_id:
            return None
        return state

    def list_jobs(self, *, tenant_id: str) -> list[WorkflowJobState]:
        """List execution jobs scoped strictly to `tenant_id`, newest first."""
        rows = [s for s in self._jobs.values() if s.tenant_id == tenant_id]
        rows.sort(key=lambda s: s.created_at, reverse=True)
        return rows

    async def _execute_guarded(self, state: WorkflowJobState, runner: WorkflowRunnerFn) -> None:
        """Execute background task with Langfuse tenant context propagation and cleanup."""
        state.status = JobStatus.RUNNING
        state.updated_at = datetime.now(UTC)
        state.message = "Background workflow execution started."

        with self._observability.tenant_trace_context(
            tenant_id=state.tenant_id,
            session_id=state.session_id,
            metadata={"job_id": state.job_id, "workflow_type": state.workflow_type},
        ):
            try:
                await asyncio.wait_for(
                    runner(state, self._event_bus),
                    timeout=self._settings.AGENT_WORKFLOW_TIMEOUT_SECONDS,
                )
                if state.status not in {JobStatus.AWAITING_HITL, JobStatus.FAILED}:
                    state.status = JobStatus.COMPLETED
                    state.updated_at = datetime.now(UTC)
                    if (
                        not state.message
                        or state.message == "Background workflow execution started."
                    ):
                        state.message = "Foundation execution pipeline completed."
                    await self._event_bus.publish(
                        StreamEventSchema(
                            event_id=f"evt_{uuid.uuid4().hex[:8]}",
                            event_type="stream_complete",
                            job_id=state.job_id,
                            status=state.status,
                            message=state.message,
                            data={"trace_id": state.trace_id},
                        )
                    )
            except Exception as exc:
                error_category = classify_workflow_error_category(exc)
                logger.error(
                    "workflow_execution_failed",
                    job_id=state.job_id,
                    error_category=error_category,
                )
                state.status = JobStatus.FAILED
                state.updated_at = datetime.now(UTC)
                state.message = f"Workflow failed ({error_category})."
                await self._event_bus.publish(
                    StreamEventSchema(
                        event_id=f"evt_{uuid.uuid4().hex[:8]}",
                        event_type="workflow_failed",
                        job_id=state.job_id,
                        status=state.status,
                        message=state.message,
                        data={
                            "trace_id": state.trace_id,
                            "error_category": error_category,
                        },
                    )
                )
            finally:
                await self._event_bus.close_job_stream(state.job_id)
                await self._observability.flush()

    async def _orchestrator_runner(self, state: WorkflowJobState, bus: WorkflowEventBus) -> None:
        """Run multi-agent LangGraph setup workflow and stream sanitized events over SSE."""
        user_id = str(state.input_payload.get("user_id", state.tenant_id))
        async for evt in self._orchestrator.stream_setup_workflow(
            tenant_id=state.tenant_id,
            session_id=state.session_id,
            user_id=user_id,
            startup_intake=state.input_payload,
        ):
            evt_type = str(evt.get("event_type", "agent_progress"))
            if evt_type == "workflow_failed":
                meta = dict(evt.get("metadata") or {})
                error_category = str(meta.get("error_category", "workflow_error"))
                state.status = JobStatus.FAILED
                state.updated_at = datetime.now(UTC)
                state.message = f"Workflow failed ({error_category})."
                await bus.publish(
                    StreamEventSchema(
                        event_id=f"evt_{uuid.uuid4().hex[:8]}",
                        event_type="workflow_failed",
                        job_id=state.job_id,
                        status=JobStatus.FAILED,
                        message=state.message,
                        data={
                            "trace_id": state.trace_id,
                            "error_category": error_category,
                        },
                    )
                )
                return
            status_val = (
                JobStatus.AWAITING_HITL if evt_type == "hitl_interrupt" else JobStatus.RUNNING
            )
            state.status = status_val
            state.updated_at = datetime.now(UTC)
            state.message = str(evt.get("progress_summary", ""))
            await bus.publish(
                StreamEventSchema(
                    event_id=f"evt_{uuid.uuid4().hex[:8]}",
                    event_type=evt_type,
                    job_id=state.job_id,
                    status=status_val,
                    message=state.message,
                    data=evt,
                )
            )
            if evt_type == "hitl_interrupt":
                break

    async def _default_foundation_runner(
        self, state: WorkflowJobState, bus: WorkflowEventBus
    ) -> None:
        """Phase 1 foundation lifecycle runner (no business agent logic implemented yet)."""
        await bus.publish(
            StreamEventSchema(
                event_id=f"evt_{uuid.uuid4().hex[:8]}",
                event_type="execution_status",
                job_id=state.job_id,
                status=JobStatus.RUNNING,
                message=(
                    f"Execution engine initialized thread {self.build_thread_id(state.tenant_id, state.session_id)} "
                    "(Phase 1 foundation runtime — business agents scheduled for Phase 3)."
                ),
                data={
                    "workflow_type": state.workflow_type,
                    "thread_id": self.build_thread_id(state.tenant_id, state.session_id),
                },
            )
        )
        await asyncio.sleep(0)

    async def shutdown(self) -> None:
        """Cancel and await active background workflow tasks gracefully."""
        pending = list(self._tasks.values())
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        await self._observability.flush()
