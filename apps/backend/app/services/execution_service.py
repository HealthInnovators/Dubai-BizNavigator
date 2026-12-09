"""Service coordinating async workflow jobs, multi-agent HITL flows, and SSE streams."""

from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from app.agents.contracts import HITLDecisionPayload
from app.agents.vfs import extract_plain_vfs_snapshot
from app.core.exceptions import NotFoundError
from app.schemas.common import (
    StreamEventSchema,
    WorkflowJobCreateRequest,
    WorkflowJobResponse,
)
from app.workflows.engine import AgentExecutionEngine, WorkflowJobState
from app.workflows.events import WorkflowEventBus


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
    ) -> WorkflowJobResponse:
        """Submit an asynchronous background workflow job."""
        payload = dict(request.input_payload)
        if user_id and "user_id" not in payload:
            payload["user_id"] = user_id
        state = await self._engine.submit_job(
            tenant_id=tenant_id,
            session_id=request.session_id,
            workflow_type=request.workflow_type,
            input_payload=payload,
        )
        return self._to_response(state)

    async def get_workflow_status(self, *, tenant_id: str, job_id: str) -> WorkflowJobResponse:
        """Fetch status of a tenant-scoped workflow job."""
        state = self._engine.get_job(tenant_id=tenant_id, job_id=job_id)
        if state is None:
            raise NotFoundError(f"Workflow job '{job_id}' was not found for tenant.")
        return self._to_response(state)

    async def list_workflow_jobs(self, *, tenant_id: str) -> list[WorkflowJobResponse]:
        """List workflow jobs scoped strictly to `tenant_id`."""
        return [self._to_response(s) for s in self._engine.list_jobs(tenant_id=tenant_id)]

    async def stream_workflow_events(
        self, *, tenant_id: str, job_id: str
    ) -> AsyncGenerator[StreamEventSchema, None]:
        """Stream real-time SSE events for a tenant-owned workflow job."""
        state = self._engine.get_job(tenant_id=tenant_id, job_id=job_id)
        if state is None:
            raise NotFoundError(f"Workflow job '{job_id}' was not found for tenant.")
        async for event in self._event_bus.subscribe(job_id, replay_existing=True):
            yield event

    async def get_setup_state(self, *, tenant_id: str, session_id: str) -> dict[str, Any]:
        """Fetch persisted multi-agent state & VFS artifacts scoped strictly to tenant."""
        raw = await self._engine.orchestrator.get_state(
            tenant_id=tenant_id,
            session_id=session_id,
        )
        if not raw:
            raise NotFoundError(f"Setup session '{session_id}' not found for tenant.")
        files = extract_plain_vfs_snapshot(dict(raw.get("files") or {}))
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
        }

    async def approve_hitl_gate(
        self,
        *,
        tenant_id: str,
        session_id: str,
        decision: HITLDecisionPayload,
    ) -> dict[str, Any]:
        """Resume a paused HITL Gate 1 or Gate 2 workflow checkpoint and return events + state."""
        existing = await self._engine.orchestrator.get_state(
            tenant_id=tenant_id,
            session_id=session_id,
        )
        if not existing:
            raise NotFoundError(f"Setup session '{session_id}' not found for tenant.")

        events: list[dict[str, Any]] = []
        async for evt in self._engine.orchestrator.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=decision,
        ):
            events.append(evt)
        updated = await self.get_setup_state(tenant_id=tenant_id, session_id=session_id)
        return {"events": events, "state": updated}

    async def cancel_setup_workflow(self, *, tenant_id: str, session_id: str) -> dict[str, Any]:
        """Cancel a tenant-scoped multi-agent setup workflow cleanly."""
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
