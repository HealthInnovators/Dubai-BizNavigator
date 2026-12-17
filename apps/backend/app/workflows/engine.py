"""Independent async workflow execution engine decoupled from FastAPI HTTP handling."""

from __future__ import annotations

import asyncio
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

from langgraph.checkpoint.memory import MemorySaver

from app.agents.contracts import HITLDecisionPayload, WorkflowPhase
from app.agents.orchestrator import DubaiBizNavigatorOrchestrator
from app.core.config import Settings
from app.core.exceptions import ConflictError, ExternalServiceError
from app.core.logging import get_logger
from app.guardrails.port import GuardrailsPort
from app.memory.mem0_service import Mem0MemoryService
from app.observability.langfuse_client import LangfuseObservabilityService
from app.repositories.workflow_repo import SAFE_MESSAGES, TERMINAL, WorkflowRepository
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
        repository: WorkflowRepository | None = None,
    ) -> None:
        self._settings = settings
        self.repository = repository
        self._durable_checkpointer_ready = checkpointer is not None and not isinstance(
            checkpointer, MemorySaver
        )
        if repository is None and not settings.is_testing:
            raise RuntimeError("Workflow persistence is required outside explicit testing.")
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
        self._durable_checkpointer_ready = not isinstance(checkpointer, MemorySaver)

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
        user_role: str = "",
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
        if self.repository is not None:
            if workflow_type == "dubai_company_setup" and not self._durable_checkpointer_ready:
                raise RuntimeError("Durable workflow checkpointer is unavailable.")
            workspace_id = str(input_payload.get("workspace_id", ""))
            user_id = str(input_payload.get("user_id", ""))
            if not workspace_id or not user_id or not user_role:
                from app.core.exceptions import ValidationError

                raise ValidationError(
                    "An authorized workspace and authenticated actor are required."
                )
            await self.repository.create(
                tenant_id=tenant_id,
                session_id=session_id,
                job_id=job_id,
                workflow_type=workflow_type,
                trace_id=trace_id,
                workspace_id=workspace_id,
                user_id=user_id,
                role=user_role,
            )
        else:
            self._jobs[job_id] = state

        target_runner = runner or (
            self._orchestrator_runner
            if workflow_type == "dubai_company_setup"
            else self._default_foundation_runner
        )
        task = asyncio.create_task(
            self._execute_durable(state, target_runner)
            if self.repository is not None
            else self._execute_guarded(state, target_runner),
            name=f"workflow-{job_id}",
        )
        self._tasks[job_id] = task
        task.add_done_callback(lambda _t: self._tasks.pop(job_id, None))
        return state

    async def fetch_job(self, *, tenant_id: str, job_id: str) -> WorkflowJobState | None:
        if self.repository is None:
            return self.get_job(tenant_id=tenant_id, job_id=job_id)
        return self._from_record(await self.repository.get(tenant_id, job_id))

    async def fetch_jobs(self, *, tenant_id: str) -> list[WorkflowJobState]:
        if self.repository is None:
            return self.list_jobs(tenant_id=tenant_id)
        return [self._from_record(r) for r in await self.repository.list_jobs(tenant_id)]

    @staticmethod
    def _from_record(row: Any) -> WorkflowJobState:
        status = JobStatus(row.status)
        message = SAFE_MESSAGES[status]
        if row.error_message == "dispatch_reference_review_required":
            message = "Queued execution references require authorization/recovery review."
        elif row.cancel_requested and status == JobStatus.RUNNING:
            message = "Cancellation requested; worker acknowledgement pending."
        elif (
            status == JobStatus.RUNNING
            and row.lease_expires_at is not None
            and row.lease_expires_at <= datetime.now(UTC)
        ):
            message = "Worker lease expired; checkpoint recovery requires operator review."
        return WorkflowJobState(
            job_id=row.public_job_id,
            tenant_id=str(row.tenant_id),
            session_id=row.session_id,
            workflow_type=row.workflow_type,
            status=status,
            trace_id=row.trace_id,
            created_at=row.created_at,
            updated_at=row.updated_at,
            message=message,
        )

    async def _execute_durable(
        self,
        state: WorkflowJobState,
        runner: WorkflowRunnerFn,
        *,
        resume: bool = False,
        owner: str | None = None,
        propagate_errors: bool = False,
    ) -> None:
        repository = self.repository
        assert repository is not None
        token = owner or uuid.uuid4().hex
        execution: asyncio.Task[None] | None = None
        heartbeat: asyncio.Task[None] | None = None
        try:
            if owner is None:
                await repository.claim(state.tenant_id, state.job_id, token, resume=resume)
            state.status = JobStatus.RUNNING

            async def keep_lease() -> None:
                while True:
                    await asyncio.sleep(15)
                    if not await repository.heartbeat(state.tenant_id, state.job_id, token):
                        raise asyncio.CancelledError

            with (
                self._event_bus.publisher(state.tenant_id, token),
                self._observability.tenant_trace_context(
                    tenant_id=state.tenant_id,
                    session_id=state.session_id,
                    metadata={"job_id": state.job_id},
                ),
            ):
                await self._event_bus.publish(
                    StreamEventSchema(
                        event_id="pending",
                        event_type="execution_status",
                        job_id=state.job_id,
                        status=JobStatus.RUNNING,
                        message="",
                        data={},
                    )
                )

                async def invoke_runner() -> None:
                    await runner(state, self._event_bus)

                execution = asyncio.create_task(invoke_runner())
                heartbeat = asyncio.create_task(keep_lease())
                done, _ = await asyncio.wait(
                    {execution, heartbeat},
                    timeout=self._settings.AGENT_WORKFLOW_TIMEOUT_SECONDS,
                    return_when=asyncio.FIRST_COMPLETED,
                )
                if execution not in done:
                    if heartbeat in done:
                        await heartbeat
                    raise TimeoutError("Workflow execution budget exhausted")
                await execution
                if state.status not in {JobStatus.AWAITING_HITL, *TERMINAL}:
                    reference = (
                        await self._orchestrator.recovery_reference(
                            tenant_id=state.tenant_id,
                            session_id=state.session_id,
                        )
                        if state.workflow_type == "dubai_company_setup"
                        else {}
                    )
                    if state.workflow_type == "dubai_company_setup":
                        final_state = await self._orchestrator.get_state(
                            tenant_id=state.tenant_id,
                            session_id=state.session_id,
                        )
                        if (
                            not reference.get("checkpoint_id")
                            or final_state.get("phase") != WorkflowPhase.COMPLETED.value
                        ):
                            raise ConflictError(
                                "Setup workflow has no verified completed checkpoint."
                            )
                    await self._event_bus.publish(
                        StreamEventSchema(
                            event_id="pending",
                            event_type="stream_complete",
                            job_id=state.job_id,
                            status=JobStatus.COMPLETED,
                            message="",
                            data={},
                        ),
                        checkpoint_id=reference.get("checkpoint_id"),
                    )
                    state.status = JobStatus.COMPLETED
        except (Exception, asyncio.CancelledError) as exc:
            if execution is not None:
                execution.cancel()
                await asyncio.gather(execution, return_exceptions=True)
            # Do not overwrite a terminal/HITL state or steal an expired lease.
            try:
                row = await repository.get(state.tenant_id, state.job_id)
                if row.owner_token == token and row.status == JobStatus.RUNNING:
                    status = JobStatus.CANCELLED if row.cancel_requested else JobStatus.FAILED
                    await repository.append(
                        state.tenant_id,
                        StreamEventSchema(
                            event_id="pending",
                            event_type="stream_error",
                            job_id=state.job_id,
                            status=status,
                            message="",
                            data={},
                        ),
                        token,
                    )
            except Exception as persist_error:
                logger.error(
                    "workflow_final_status_not_persisted", error=type(persist_error).__name__
                )
            logger.warning(
                "workflow_execution_stopped", job_id=state.job_id, error=type(exc).__name__
            )
            if isinstance(exc, asyncio.CancelledError):
                raise
            if propagate_errors:
                raise ExternalServiceError(
                    "Workflow execution failed; recovery review required."
                ) from None
        finally:
            for task in (execution, heartbeat):
                if task is not None and not task.done():
                    task.cancel()
            await asyncio.gather(
                *(t for t in (execution, heartbeat) if t is not None), return_exceptions=True
            )
            await self._observability.flush()

    async def dispatch_queued_diagnostic(self, tenant_id: str) -> bool:
        """Use the same claim/execute path as API tasks, without reconstructing setup input."""
        if self.repository is None:
            raise RuntimeError("Durable repository required for dispatch.")
        token = uuid.uuid4().hex
        row = await self.repository.claim_next_diagnostic(tenant_id, token)
        if row is None:
            return False
        state = self._from_record(row)
        task = asyncio.create_task(
            self._execute_durable(
                state,
                self._default_foundation_runner,
                owner=token,
                propagate_errors=True,
            ),
            name=f"dispatch-{state.job_id}",
        )
        self._tasks[state.job_id] = task
        task.add_done_callback(lambda _t: self._tasks.pop(state.job_id, None))
        await task
        return True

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
                if state.status not in {JobStatus.AWAITING_HITL, *TERMINAL}:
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
                logger.error(
                    "workflow_execution_failed", job_id=state.job_id, error=type(exc).__name__
                )
                state.status = JobStatus.FAILED
                state.updated_at = datetime.now(UTC)
                state.message = "Workflow execution failed; review required."
                await self._event_bus.publish(
                    StreamEventSchema(
                        event_id=f"evt_{uuid.uuid4().hex[:8]}",
                        event_type="stream_error",
                        job_id=state.job_id,
                        status=state.status,
                        message=state.message,
                        data={"trace_id": state.trace_id},
                    )
                )
            finally:
                await self._event_bus.close_job_stream(state.job_id)
                await self._observability.flush()

    async def _orchestrator_runner(self, state: WorkflowJobState, bus: WorkflowEventBus) -> None:
        """Run multi-agent LangGraph setup workflow and stream sanitized events over SSE."""
        user_id = str(state.input_payload.get("user_id", state.tenant_id))
        pending_interrupt: StreamEventSchema | None = None
        async for evt in self._orchestrator.stream_setup_workflow(
            tenant_id=state.tenant_id,
            session_id=state.session_id,
            user_id=user_id,
            startup_intake=state.input_payload,
        ):
            evt_type = str(evt.get("event_type", "agent_progress"))
            status_val = (
                JobStatus.AWAITING_HITL if evt_type == "hitl_interrupt" else JobStatus.RUNNING
            )
            if evt.get("status") in {"failed", "cancelled"}:
                status_val = JobStatus(str(evt["status"]))
            state.status = status_val
            state.updated_at = datetime.now(UTC)
            state.message = str(evt.get("progress_summary", ""))
            event = StreamEventSchema(
                event_id=f"evt_{uuid.uuid4().hex[:8]}",
                event_type=evt_type,
                job_id=state.job_id,
                status=status_val,
                message=state.message,
                data=evt,
            )
            if evt_type == "hitl_interrupt" and self.repository is not None:
                pending_interrupt = event
            else:
                await bus.publish(event)
        # Exhaust the graph generator before indexing its final saved interrupt.
        if pending_interrupt is not None:
            reference = await self._orchestrator.recovery_reference(
                tenant_id=state.tenant_id,
                session_id=state.session_id,
            )
            if not reference.get("checkpoint_id") or not reference.get("gate"):
                raise ConflictError("Durable HITL checkpoint was not saved.")
            await bus.publish(pending_interrupt, checkpoint_id=reference["checkpoint_id"])

    async def resume_durable(
        self, *, tenant_id: str, session_id: str, decision: HITLDecisionPayload
    ) -> list[dict[str, Any]]:
        repository = self.repository
        assert repository is not None
        if not self._durable_checkpointer_ready:
            raise ConflictError("Durable checkpointer is unavailable.")
        row = await repository.for_session(tenant_id, session_id)
        reference = await self._orchestrator.recovery_reference(
            tenant_id=tenant_id, session_id=session_id
        )
        gate = reference.get("gate") or {}
        if (
            row.status != JobStatus.AWAITING_HITL
            or not row.checkpoint_id
            or row.checkpoint_id != reference.get("checkpoint_id")
            or gate.get("gate_id") != decision.gate_id
            or gate.get("gate_type") != decision.gate_type
            or (decision.decision == "approve" and not decision.authorized_by_user)
        ):
            raise ConflictError("Approval does not match the current durable checkpoint gate.")
        token = uuid.uuid4().hex
        await repository.claim(
            tenant_id,
            str(row.public_job_id),
            token,
            resume=True,
            expected_checkpoint_id=str(reference["checkpoint_id"]),
        )
        state = self._from_record(row)
        events: list[dict[str, Any]] = []

        async def resume_runner(job: WorkflowJobState, bus: WorkflowEventBus) -> None:
            pending_interrupt: StreamEventSchema | None = None
            async for event in self._orchestrator.resume_hitl(
                tenant_id=tenant_id,
                session_id=session_id,
                decision=decision,
            ):
                events.append(event)
                status = (
                    JobStatus.AWAITING_HITL
                    if event.get("event_type") == "hitl_interrupt"
                    else JobStatus.RUNNING
                )
                if event.get("status") in {"failed", "cancelled"}:
                    status = JobStatus(str(event["status"]))
                stream_event = StreamEventSchema(
                    event_id="pending",
                    event_type=str(event.get("event_type", "agent_progress")),
                    job_id=job.job_id,
                    status=status,
                    message="",
                    data=event,
                )
                if status == JobStatus.AWAITING_HITL:
                    pending_interrupt = stream_event
                else:
                    await bus.publish(stream_event)
                job.status = status
            if pending_interrupt is not None:
                checkpoint = await self._orchestrator.recovery_reference(
                    tenant_id=tenant_id, session_id=session_id
                )
                if not checkpoint.get("checkpoint_id") or not checkpoint.get("gate"):
                    raise ConflictError("Durable HITL checkpoint was not saved.")
                await bus.publish(pending_interrupt, checkpoint_id=checkpoint["checkpoint_id"])
            if job.status == JobStatus.RUNNING:
                final = await self._orchestrator.get_state(
                    tenant_id=tenant_id, session_id=session_id
                )
                terminal_phase = {
                    WorkflowPhase.FAILED.value: JobStatus.FAILED,
                    WorkflowPhase.CANCELLED.value: JobStatus.CANCELLED,
                }.get(str(final.get("phase")))
                if terminal_phase is not None:
                    job.status = terminal_phase
                    checkpoint = await self._orchestrator.recovery_reference(
                        tenant_id=tenant_id,
                        session_id=session_id,
                    )
                    await bus.publish(
                        StreamEventSchema(
                            event_id="pending",
                            event_type="stream_complete",
                            job_id=job.job_id,
                            status=job.status,
                            message="",
                            data={},
                        ),
                        checkpoint_id=checkpoint.get("checkpoint_id"),
                    )

        task = asyncio.create_task(
            self._execute_durable(
                state, resume_runner, resume=True, owner=token, propagate_errors=True
            )
        )
        self._tasks[state.job_id] = task
        task.add_done_callback(lambda _t: self._tasks.pop(state.job_id, None))
        await task
        return events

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
