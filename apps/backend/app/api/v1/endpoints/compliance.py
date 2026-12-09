"""Phase 12 UAE Tax & Regulatory Compliance Engine, Calendar & Change Management APIs."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.api.deps import AppContainer, get_container, require_permission
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.schemas.compliance import (
    CalendarNotificationDispatchResponse,
    EvaluateRegulatoryChangeRequest,
    EvaluateRegulatoryChangeResponse,
    PersistedComplianceAssessmentSummary,
    RunComplianceAssessmentRequest,
    TriggerCalendarNotificationsRequest,
    WorkspaceCalendarItemResponse,
    WorkspaceComplianceAssessmentResponse,
)
from app.services.compliance_service import UAEComplianceService

router = APIRouter(prefix="/compliance", tags=["UAE Tax & Regulatory Compliance"])


@router.post(
    "/workspaces/{workspace_id}/assess",
    response_model=WorkspaceComplianceAssessmentResponse,
)
async def run_workspace_compliance_assessment(
    workspace_id: uuid.UUID,
    payload: RunComplianceAssessmentRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    container: AppContainer = Depends(get_container),
) -> WorkspaceComplianceAssessmentResponse:
    """Evaluate Corporate Tax, VAT, UBO, AML/KYC, ESR & Licensing via verified official sources."""
    svc = UAEComplianceService(
        settings=container.settings,
        database=container.database,
        email_delivery=container.email_delivery,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.assess_workspace_compliance(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            request=payload,
        )


@router.get(
    "/workspaces/{workspace_id}/assessments",
    response_model=list[PersistedComplianceAssessmentSummary],
)
async def list_workspace_compliance_assessments(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[PersistedComplianceAssessmentSummary]:
    """List preserved historical and current compliance assessments for workspace."""
    svc = UAEComplianceService(
        settings=container.settings,
        database=container.database,
        email_delivery=container.email_delivery,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.list_assessments(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
        )


@router.get(
    "/workspaces/{workspace_id}/calendar",
    response_model=list[WorkspaceCalendarItemResponse],
)
async def get_workspace_compliance_calendar(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[WorkspaceCalendarItemResponse]:
    """Retrieve workspace-specific statutory deadlines, responsible parties & reminders."""
    svc = UAEComplianceService(
        settings=container.settings,
        database=container.database,
        email_delivery=container.email_delivery,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.list_calendar(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
        )


@router.post(
    "/workspaces/{workspace_id}/calendar/notify",
    response_model=CalendarNotificationDispatchResponse,
)
async def trigger_compliance_calendar_reminders(
    workspace_id: uuid.UUID,
    payload: TriggerCalendarNotificationsRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> CalendarNotificationDispatchResponse:
    """Dispatch email and in-app notifications for upcoming compliance calendar deadlines."""
    svc = UAEComplianceService(
        settings=container.settings,
        database=container.database,
        email_delivery=container.email_delivery,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.dispatch_calendar_notifications(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            reference_date=payload.reference_date,
        )


@router.post(
    "/changes/evaluate",
    response_model=EvaluateRegulatoryChangeResponse,
)
async def evaluate_regulatory_change_endpoint(
    payload: EvaluateRegulatoryChangeRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.COMPLIANCE_REVIEW)),
    container: AppContainer = Depends(get_container),
) -> EvaluateRegulatoryChangeResponse:
    """Evaluate a detected regulatory update, emit impact alerts, & preserve prior assessments."""
    svc = UAEComplianceService(
        settings=container.settings,
        database=container.database,
        email_delivery=container.email_delivery,
    )
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.evaluate_regulatory_change_for_tenant(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            request=payload,
        )
