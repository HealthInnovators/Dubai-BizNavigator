"""Phase 11 Corporate Banking Readiness, Financial Projections, Business Plan & Submission APIs."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, Response

from app.api.deps import AppContainer, get_container, require_permission
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.schemas.banking import (
    ApproveBankingPackageRequest,
    AssessReadinessRequest,
    BankingPackageResponse,
    BankingPartnerSummary,
    CreateProjectionsRequest,
    EditAssumptionsRequest,
    PersistedFinancialProjectionResponse,
    SubmitBankingPackageRequest,
    SubmitBankingPackageResponse,
)
from app.services.banking_service import CorporateBankingService

router = APIRouter(prefix="/banking", tags=["Corporate Banking Readiness"])


@router.get("/partners", response_model=list[BankingPartnerSummary])
async def list_banking_partners_and_requirements(
    jurisdiction_pathway: str = Query(default="FreeZone"),
    licence_category: str = Query(default="Technology"),
    is_uae_resident_founder: bool = Query(default=False),
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[BankingPartnerSummary]:
    """List sandbox/mock banking partner adapters and 13-category KYB/KYC requirements."""
    _ = auth
    svc = CorporateBankingService(settings=container.settings, database=container.database)
    return await svc.list_partners(
        jurisdiction_pathway=jurisdiction_pathway,
        licence_category=licence_category,
        is_uae_resident_founder=is_uae_resident_founder,
    )


@router.post(
    "/workspaces/{workspace_id}/projections",
    response_model=PersistedFinancialProjectionResponse,
)
async def create_financial_projections(
    workspace_id: uuid.UUID,
    payload: CreateProjectionsRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> PersistedFinancialProjectionResponse:
    """Compute and persist deterministic 12-month Revenue, COGS, OpEx, P&L, WC & Cash-Flow."""
    svc = CorporateBankingService(settings=container.settings, database=container.database)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.create_financial_projections(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            request=payload,
        )


@router.patch(
    "/projections/{projection_id}/assumptions",
    response_model=PersistedFinancialProjectionResponse,
)
async def edit_financial_projection_assumptions(
    projection_id: uuid.UUID,
    payload: EditAssumptionsRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_WRITE)),
    container: AppContainer = Depends(get_container),
) -> PersistedFinancialProjectionResponse:
    """Update assumptions (marked `user_provided`) and recalculate financial statements cleanly."""
    svc = CorporateBankingService(settings=container.settings, database=container.database)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.update_projection_assumptions(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            projection_id=projection_id,
            request=payload,
        )


@router.post(
    "/workspaces/{workspace_id}/readiness",
    response_model=BankingPackageResponse,
)
async def assess_banking_readiness_and_plan(
    workspace_id: uuid.UUID,
    payload: AssessReadinessRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    container: AppContainer = Depends(get_container),
) -> BankingPackageResponse:
    """Run 8-dimension KYB readiness scoring, 17-section business plan & banking package assembly."""
    svc = CorporateBankingService(settings=container.settings, database=container.database)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.assess_and_build_package(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
            request=payload,
        )


@router.get("/workspaces/{workspace_id}/business-plan/pdf")
async def export_business_plan_pdf(
    workspace_id: uuid.UUID,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> Response:
    """Export the 17-section bank-ready business plan as a downloadable multi-page PDF."""
    svc = CorporateBankingService(settings=container.settings, database=container.database)
    async with container.database.tenant_session(auth.tenant_id) as session:
        pdf_bytes, fname = await svc.export_latest_business_plan_pdf(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            workspace_id=workspace_id,
        )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{fname}"'},
    )


@router.post("/packages/{package_id}/approve")
async def approve_banking_package_endpoint(
    package_id: uuid.UUID,
    payload: ApproveBankingPackageRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.HITL_APPROVE)),
    container: AppContainer = Depends(get_container),
) -> dict[str, object]:
    """Record explicit HITL authorization & partner integration approval before dispatch."""
    svc = CorporateBankingService(settings=container.settings, database=container.database)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.approve_banking_package(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            package_id=package_id,
            request=payload,
        )


@router.post(
    "/packages/{package_id}/submit",
    response_model=SubmitBankingPackageResponse,
)
async def submit_banking_package_endpoint(
    package_id: uuid.UUID,
    payload: SubmitBankingPackageRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.HITL_APPROVE)),
    container: AppContainer = Depends(get_container),
) -> SubmitBankingPackageResponse:
    """Submit banking package via sandbox adapter after HITL + partner integration verification."""
    svc = CorporateBankingService(settings=container.settings, database=container.database)
    async with container.database.tenant_session(auth.tenant_id) as session:
        return await svc.submit_banking_package(
            session=session,
            tenant_id=auth.tenant_id,
            user_id=auth.user_id,
            role_name=auth.role,
            package_id=package_id,
            request=payload,
        )
