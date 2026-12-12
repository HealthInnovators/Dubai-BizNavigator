"""Phase 9 Business Model Analyzer, Intake Save/Resume & Licensing Strategist endpoints."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends

from app.api.deps import AppContainer, get_container, require_permission
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.licensing.intake import BusinessIntakeProfile
from app.schemas.licensing import (
    AnalyzeLicensingRequest,
    LicensingRecommendationDecisionRequest,
    PersistedLicensingRecommendationResponse,
    SavedIntakeResponse,
)
from app.services.licensing_service import LicensingAdvisoryService

router = APIRouter(prefix="/licensing", tags=["Business Model Analyzer & Licensing"])


@router.put("/intake/{workspace_id}", response_model=SavedIntakeResponse)
async def save_business_intake_draft(
    workspace_id: uuid.UUID,
    payload: BusinessIntakeProfile,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> SavedIntakeResponse:
    """Save an incomplete or complete 18-field business profile for later resume."""
    svc = LicensingAdvisoryService(settings=container.settings)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.save_intake_profile(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            intake=payload,
        )


@router.get("/intake/{workspace_id}", response_model=SavedIntakeResponse)
async def resume_business_intake(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> SavedIntakeResponse:
    """Resume previously saved business intake draft scoped to active tenant."""
    svc = LicensingAdvisoryService(settings=container.settings)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.load_intake_profile(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
        )


@router.post(
    "/workspaces/{workspace_id}/analyze",
    response_model=PersistedLicensingRecommendationResponse,
)
async def analyze_workspace_licensing(
    workspace_id: uuid.UUID,
    payload: AnalyzeLicensingRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    container: AppContainer = Depends(get_container),
) -> PersistedLicensingRecommendationResponse:
    """Evaluate Mainland DET (Normal/Instant) vs Free Zones using explainable weighted scoring."""
    svc = LicensingAdvisoryService(settings=container.settings)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.analyze_and_persist(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            request=payload,
        )


@router.get(
    "/workspaces/{workspace_id}/recommendation",
    response_model=PersistedLicensingRecommendationResponse,
)
async def get_latest_workspace_recommendation(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> PersistedLicensingRecommendationResponse:
    """Retrieve latest licensing matrix, scoring rationale & approval status."""
    svc = LicensingAdvisoryService(settings=container.settings)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.get_latest_recommendation(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
        )


@router.post(
    "/recommendations/{recommendation_id}/decision",
    response_model=PersistedLicensingRecommendationResponse,
)
async def record_recommendation_decision(
    recommendation_id: uuid.UUID,
    payload: LicensingRecommendationDecisionRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.HITL_APPROVE)),
    container: AppContainer = Depends(get_container),
) -> PersistedLicensingRecommendationResponse:
    """Require explicit founder selection/approval before proceeding to registration prep."""
    svc = LicensingAdvisoryService(settings=container.settings)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.record_founder_decision(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            recommendation_id=recommendation_id,
            decision=payload,
        )


@router.post("/workspaces/{workspace_id}/proceed-check")
async def verify_registration_gate_ready(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    container: AppContainer = Depends(get_container),
) -> dict[str, str | int | bool]:
    """Verify explicit founder licensing selection exists before starting registration preparation."""
    svc = LicensingAdvisoryService(settings=container.settings)
    async with container.database.tenant_session(auth.tenant_id) as session:
        rec = await svc.assert_can_proceed_to_registration(
            session=session,
            tenant_id=auth.tenant_id,
            workspace_id=workspace_id,
        )
        return {
            "can_proceed": True,
            "recommendation_id": str(rec.id),
            "recommendation_version": rec.recommendation_version,
            "selected_jurisdiction": rec.selected_jurisdiction or "",
            "selected_licence_type": rec.selected_licence_type or "",
            "user_decision": rec.user_decision or "",
        }
