"""Server-Sent Events (SSE) endpoints for real-time execution updates."""

from __future__ import annotations

from collections.abc import AsyncGenerator

from fastapi import APIRouter, Depends, Header
from fastapi.responses import StreamingResponse

from app.api.deps import get_execution_service, require_permission
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.services.execution_service import ExecutionService
from app.workflows.events import format_sse_event

router = APIRouter(prefix="/workflows", tags=["Workflow Streaming (SSE)"])


def _build_sse_response(generator: AsyncGenerator[str, None]) -> StreamingResponse:
    return StreamingResponse(
        generator,
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/jobs/{job_id}/events")
@router.post("/jobs/{job_id}/stream")
async def stream_workflow_job_events(
    job_id: str,
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID", max_length=80),
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    service: ExecutionService = Depends(get_execution_service),
) -> StreamingResponse:
    """Stream real-time execution updates over SSE for an authenticated tenant's job."""
    await service.get_workflow_status(
        tenant_id=str(auth.tenant_id),
        job_id=job_id,
        user_id=str(auth.user_id),
        user_role=str(auth.role),
    )
    await service.validate_event_cursor(
        tenant_id=str(auth.tenant_id), job_id=job_id, cursor=last_event_id
    )

    async def _event_generator() -> AsyncGenerator[str, None]:
        async for event in service.stream_workflow_events(
            tenant_id=str(auth.tenant_id),
            job_id=job_id,
            user_id=str(auth.user_id),
            user_role=str(auth.role),
            after_event_id=last_event_id,
        ):
            yield format_sse_event(event)

    return _build_sse_response(_event_generator())
