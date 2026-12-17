"""Service coordinating async workflow jobs, multi-agent HITL flows, and SSE streams."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from app.agents.contracts import HITLDecisionPayload
from app.agents.vfs import extract_plain_vfs_snapshot
from app.core.exceptions import AuthorizationError, NotFoundError
from app.schemas.common import (
    StreamEventSchema,
    WorkflowJobCreateRequest,
    WorkflowJobResponse,
)
from app.workflows.engine import AgentExecutionEngine, WorkflowJobState
from app.workflows.events import WorkflowEventBus
from app.workflows.recovery import assess_recovery


class ExecutionService:
    """Application-level orchestrator binding REST triggers to decoupled engine execution."""

    def __init__(
        self,
        *,
        engine: AgentExecutionEngine,
        event_bus: WorkflowEventBus,
    ) -> None:
        self._engine = engine
        self._event_bus = event_bus

    async def enqueue_workflow(
        self,
        *,
        tenant_id: str,
        request: WorkflowJobCreateRequest,
        user_id: str | None = None,
        user_role: str = "",
    ) -> WorkflowJobResponse:
        """Submit an asynchronous background workflow job."""
        payload = dict(request.input_payload)
        if user_id:
            payload["user_id"] = user_id
        state = await self._engine.submit_job(
            tenant_id=tenant_id,
            session_id=request.session_id,
            workflow_type=request.workflow_type,
            input_payload=payload,
            user_role=user_role,
        )
        return self._to_response(state)

    async def _authorize(
        self,
        tenant_id: str,
        job_id: str,
        user_id: str | None,
        user_role: str,
        *,
        write: bool = False,
    ) -> None:
        if self._engine.repository is not None:
            if not user_id or not user_role:
                raise AuthorizationError("Authenticated workflow actor required.")
            await self._engine.repository.authorize(
                tenant_id, job_id, user_id, user_role, write=write
            )

    async def get_workflow_status(
        self, *, tenant_id: str, job_id: str, user_id: str | None = None, user_role: str = ""
    ) -> WorkflowJobResponse:
        """Fetch status of a tenant-scoped workflow job."""
        await self._authorize(tenant_id, job_id, user_id, user_role)
        state = await self._engine.fetch_job(tenant_id=tenant_id, job_id=job_id)
        if state is None:
            raise NotFoundError(f"Workflow job '{job_id}' was not found for tenant.")
        return self._to_response(state)

    async def list_workflow_jobs(
        self, *, tenant_id: str, user_id: str | None = None, user_role: str = ""
    ) -> list[WorkflowJobResponse]:
        """List workflow jobs scoped strictly to `tenant_id`."""
        result = []
        for state in await self._engine.fetch_jobs(tenant_id=tenant_id):
            try:
                await self._authorize(tenant_id, state.job_id, user_id, user_role)
            except AuthorizationError:
                continue
            result.append(self._to_response(state))
        return result

    async def recovery_assessment(
        self, *, tenant_id: str, job_id: str, user_id: str, user_role: str
    ) -> dict[str, Any]:
        await self._authorize(tenant_id, job_id, user_id, user_role)
        repository = self._engine.repository
        if repository is None:
            raise AuthorizationError("Recovery assessment requires durable persistence.")
        row, now = await repository.recovery_snapshot(tenant_id, job_id)
        if row.workflow_type == "foundation_diagnostic":
            return assess_recovery(row, now)
        if not self._engine._durable_checkpointer_ready:
            return {
                "job_id": job_id,
                "status": row.status,
                "automatic_resume": False,
                "action": "manual_review",
                "reason": "durable_checkpointer_unavailable",
            }
        graph = await self._engine.orchestrator.get_state(
            tenant_id=tenant_id, session_id=row.session_id
        )
        reference = await self._engine.orchestrator.recovery_reference(
            tenant_id=tenant_id, session_id=row.session_id
        )
        return assess_recovery(row, now, graph=graph, reference=reference)

    async def validate_event_cursor(
        self, *, tenant_id: str, job_id: str, cursor: str | None
    ) -> None:
        if self._engine.repository is not None:
            await self._engine.repository.page(tenant_id, job_id, cursor, limit=1)

    async def stream_workflow_events(
        self,
        *,
        tenant_id: str,
        job_id: str,
        user_id: str | None = None,
        user_role: str = "",
        after_event_id: str | None = None,
    ) -> AsyncGenerator[StreamEventSchema, None]:
        """Stream real-time SSE events for a tenant-owned workflow job."""
        await self._authorize(tenant_id, job_id, user_id, user_role)
        state = await self._engine.fetch_job(tenant_id=tenant_id, job_id=job_id)
        if state is None:
            raise NotFoundError(f"Workflow job '{job_id}' was not found for tenant.")
        async for event in self._event_bus.subscribe(
            job_id,
            replay_existing=True,
            tenant_id=tenant_id,
            after_event_id=after_event_id,
        ):
            yield event

    async def drained_stream_status(
        self,
        *,
        tenant_id: str,
        job_id: str,
        cursor: str | None,
        user_id: str,
        user_role: str,
    ) -> str | None:
        """Confirm a paused/terminal journal is exhausted at this cursor, not just rotated."""
        await self._authorize(tenant_id, job_id, user_id, user_role)
        repository = self._engine.repository
        if repository is None:
            return None
        events, status = await repository.page(tenant_id, job_id, cursor, limit=1)
        if not events and status in {"completed", "failed", "cancelled", "awaiting_hitl"}:
            return status
        return None

    async def _authorize_session(
        self,
        tenant_id: str,
        session_id: str,
        user_id: str | None,
        user_role: str,
        *,
        write: bool = False,
    ) -> str | None:
        if self._engine.repository is not None:
            row = await self._engine.repository.for_session(tenant_id, session_id)
            await self._authorize(
                tenant_id, str(row.public_job_id), user_id, user_role, write=write
            )
            return str(row.public_job_id)
        return None

    async def get_setup_state(
        self, *, tenant_id: str, session_id: str, user_id: str | None = None, user_role: str = ""
    ) -> dict[str, Any]:
        """Fetch persisted multi-agent state & VFS artifacts scoped strictly to tenant."""
        await self._authorize_session(tenant_id, session_id, user_id, user_role)
        if self._engine.repository is not None and not self._engine._durable_checkpointer_ready:
            from app.core.exceptions import ExternalServiceError

            raise ExternalServiceError("Durable checkpointer is unavailable.")
        raw = await self._engine.orchestrator.get_state(
            tenant_id=tenant_id,
            session_id=session_id,
        )
        if not raw:
            raise NotFoundError(f"Setup session '{session_id}' not found for tenant.")
        files = extract_plain_vfs_snapshot(dict(raw.get("files") or {}))
        reference = await self._engine.orchestrator.recovery_reference(
            tenant_id=tenant_id,
            session_id=session_id,
        )
        return {
            "tenant_id": raw.get("tenant_id"),
            "workflow_id": raw.get("workflow_id"),
            "session_id": raw.get("session_id"),
            "phase": raw.get("phase"),
            "step_count": raw.get("step_count", 0),
            "licensing_recommendation": raw.get("licensing_recommendation"),
            "regulatory_research": raw.get("regulatory_research"),
            "registration_payload": raw.get("registration_payload"),
            "banking_readiness": raw.get("banking_readiness"),
            "audit_report": raw.get("audit_report"),
            "artifact_manifest": raw.get("artifact_manifest", []),
            "vfs_files": files,
            "error": raw.get("error"),
            "pending_gate": reference.get("gate"),
        }

    async def approve_hitl_gate(
        self,
        *,
        tenant_id: str,
        session_id: str,
        decision: HITLDecisionPayload,
        user_id: str | None = None,
        user_role: str = "",
    ) -> dict[str, Any]:
        """Resume a paused HITL Gate 1 or Gate 2 workflow checkpoint and return events + state."""
        await self._authorize_session(tenant_id, session_id, user_id, user_role, write=True)
        if self._engine.repository is not None:
            events = await self._engine.resume_durable(
                tenant_id=tenant_id,
                session_id=session_id,
                decision=decision,
            )
            updated = await self.get_setup_state(
                tenant_id=tenant_id, session_id=session_id, user_id=user_id, user_role=user_role
            )
            return {"events": events, "state": updated}
        existing = await self._engine.orchestrator.get_state(
            tenant_id=tenant_id,
            session_id=session_id,
        )
        if not existing:
            raise NotFoundError(f"Setup session '{session_id}' not found for tenant.")

        events = []
        async for evt in self._engine.orchestrator.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=decision,
        ):
            events.append(evt)
        updated = await self.get_setup_state(tenant_id=tenant_id, session_id=session_id)
        return {"events": events, "state": updated}

    async def cancel_setup_workflow(
        self, *, tenant_id: str, session_id: str, user_id: str | None = None, user_role: str = ""
    ) -> dict[str, Any]:
        """Cancel a tenant-scoped multi-agent setup workflow cleanly."""
        job_id = await self._authorize_session(
            tenant_id, session_id, user_id, user_role, write=True
        )
        if self._engine.repository is not None and job_id is not None:
            row = await self._engine.repository.cancel(tenant_id, job_id)
            return {
                "session_id": session_id,
                "status": row.status,
                "cancel_requested": row.cancel_requested,
            }
        res = await self._engine.orchestrator.cancel_workflow(
            tenant_id=tenant_id,
            session_id=session_id,
        )
        if res.get("status") == "not_found":
            raise NotFoundError(f"Setup session '{session_id}' not found for tenant.")
        return res

    async def run_tech_startup_demo(self, *, tenant_id: str) -> dict[str, Any]:
        """Execute sample B2B SaaS tech startup setup workflow demonstration."""
        return await self._engine.orchestrator.run_tech_startup_demo(tenant_id=tenant_id)

    @staticmethod
    def _to_response(state: WorkflowJobState) -> WorkflowJobResponse:
        return WorkflowJobResponse(
            job_id=state.job_id,
            tenant_id=state.tenant_id,
            session_id=state.session_id,
            workflow_type=state.workflow_type,
            status=state.status,
            trace_id=state.trace_id,
            created_at=state.created_at,
            updated_at=state.updated_at,
            message=state.message,
        )
