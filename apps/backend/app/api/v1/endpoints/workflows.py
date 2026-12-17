"""Asynchronous workflow job submission, HITL approval, cancellation, and demo endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, status

from app.agents.contracts import HITLDecisionPayload
from app.api.deps import (
    AppContainer,
    get_container,
    get_execution_service,
    require_permission,
)
from app.core.exceptions import GuardrailBlockedError
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.schemas.common import WorkflowJobCreateRequest, WorkflowJobResponse
from app.services.execution_service import ExecutionService

router = APIRouter(prefix="/workflows", tags=["Workflow Execution"])


@router.post(
    "/jobs",
    response_model=WorkflowJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def create_workflow_job(
    payload: WorkflowJobCreateRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
    container: AppContainer = Depends(get_container),
) -> WorkflowJobResponse:
    """Enqueue an async workflow job scoped strictly to authenticated JWT tenant."""
    text_blob = " ".join(
        str(payload.input_payload.get(k, ""))
        for k in ("company_name", "industry_sector", "business_description", "prompt", "message")
        if payload.input_payload.get(k)
    ).strip()
    if text_blob:
        verdict = await container.guardrails.validate_input(
            text_blob,
            context={"tenant_id": str(auth.tenant_id), "user_id": str(auth.user_id)},
        )
        if not verdict.allowed:
            raise GuardrailBlockedError(verdict.reason)

    return await service.enqueue_workflow(
        tenant_id=str(auth.tenant_id),
        user_id=str(auth.user_id),
        user_role=str(auth.role),
        request=payload,
    )


@router.get(
    "/jobs",
    response_model=list[WorkflowJobResponse],
)
async def list_workflow_jobs(
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    service: ExecutionService = Depends(get_execution_service),
) -> list[WorkflowJobResponse]:
    """List recent agent workflow jobs belonging to the authenticated tenant."""
    return await service.list_workflow_jobs(
        tenant_id=str(auth.tenant_id), user_id=str(auth.user_id), user_role=str(auth.role)
    )


@router.get(
    "/jobs/{job_id}",
    response_model=WorkflowJobResponse,
)
async def get_workflow_job(
    job_id: str,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    service: ExecutionService = Depends(get_execution_service),
) -> WorkflowJobResponse:
    """Inspect status of a tenant-owned background workflow job."""
    return await service.get_workflow_status(
        tenant_id=str(auth.tenant_id),
        job_id=job_id,
        user_id=str(auth.user_id),
        user_role=str(auth.role),
    )


@router.get("/sessions/{session_id}/state")
async def get_setup_workflow_state(
    session_id: str,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, Any]:
    """Inspect durable LangGraph workflow state and `/workspace/*` artifacts for tenant."""
    return await service.get_setup_state(
        tenant_id=str(auth.tenant_id),
        session_id=session_id,
        user_id=str(auth.user_id),
        user_role=str(auth.role),
    )


@router.get("/jobs/{job_id}/recovery")
async def inspect_workflow_recovery(
    job_id: str,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, Any]:
    """Inspect safe recovery options; never perform replay or approve a gate."""
    return await service.recovery_assessment(
        tenant_id=str(auth.tenant_id),
        job_id=job_id,
        user_id=str(auth.user_id),
        user_role=str(auth.role),
    )


@router.post("/sessions/{session_id}/approve")
async def approve_hitl_checkpoint(
    session_id: str,
    payload: HITLDecisionPayload,
    auth: AuthContext = Depends(require_permission(PermissionCode.HITL_APPROVE)),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, Any]:
    """Approve, request edits on, or reject HITL Gate 1 or Gate 2 for a setup session."""
    return await service.approve_hitl_gate(
        tenant_id=str(auth.tenant_id),
        session_id=session_id,
        decision=payload,
        user_id=str(auth.user_id),
        user_role=str(auth.role),
    )


@router.post("/sessions/{session_id}/cancel")
async def cancel_setup_workflow(
    session_id: str,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, Any]:
    """Cancel an active or paused multi-agent workflow session cleanly."""
    return await service.cancel_setup_workflow(
        tenant_id=str(auth.tenant_id),
        session_id=session_id,
        user_id=str(auth.user_id),
        user_role=str(auth.role),
    )


@router.post("/demo")
async def run_tech_startup_demonstration(
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    service: ExecutionService = Depends(get_execution_service),
) -> dict[str, Any]:
    """Run clearly labeled sample B2B SaaS tech startup setup workflow demonstration."""
    return await service.run_tech_startup_demo(tenant_id=str(auth.tenant_id))
