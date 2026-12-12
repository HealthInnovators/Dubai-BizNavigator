"""Application service for Phase 11 Banking Readiness, Financials, Plans & Sandbox Dispatch."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.banking.adapters import (
    BANKING_ADAPTER_REGISTRY,
    BankingPartnerRequirement,
    get_banking_adapter,
)
from app.banking.business_plan import (
    BankReadyBusinessPlan,
    generate_17_section_business_plan,
    render_business_plan_pdf_bytes,
)
from app.banking.financial_engine import (
    FinancialAssumptions,
    calculate_financial_projections,
)
from app.banking.readiness_engine import BankingReadinessInputProfile, evaluate_banking_readiness
from app.core.config import Settings
from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.core.logging import redact_sensitive_value
from app.database.session import DatabaseManager
from app.models.banking import (
    BankingIntegrationLog,
    BankingPackage,
    BankingPartner,
    BankingReadinessAssessment,
    BankingRequirement,
)
from app.models.document import BusinessPlan, FinancialProjection, RegistrationPayload
from app.models.identity import AuditLog
from app.models.workspace import StartupProfile
from app.repositories.workspace_repo import WorkspaceRepository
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


class CorporateBankingService:
    """Coordinates partner adapters, financial calculations, readiness & gated submission."""

    def __init__(self, *, settings: Settings, database: DatabaseManager) -> None:
        self._settings = settings
        self._db = database

    async def sync_partner_catalog(self) -> dict[str, BankingPartner]:
        """Ensure configured sandbox/mock banking adapters exist in `banking_partners`."""
        mapping: dict[str, BankingPartner] = {}
        async with self._db.system_session() as sys_session:
            for code, adapter in BANKING_ADAPTER_REGISTRY.items():
                stmt = select(BankingPartner).where(BankingPartner.partner_code == code)
                row = (await sys_session.execute(stmt)).scalar_one_or_none()
                if row is None:
                    row = BankingPartner(
                        partner_code=adapter.partner_code,
                        display_name=adapter.display_name,
                        supports_mtls=adapter.supports_mtls,
                        is_sandbox=adapter.is_sandbox,
                        api_base_url=self._settings.BANKING_API_BASE_URL,
                    )
                    sys_session.add(row)
                    await sys_session.flush()
                    reqs = adapter.get_requirements(
                        jurisdiction_pathway="FreeZone",
                        licence_category="Technology",
                        is_uae_resident_founder=True,
                    )
                    for req in reqs:
                        sys_session.add(
                            BankingRequirement(
                                partner_id=row.id,
                                licence_category="General",
                                requirement_code=req.requirement_code,
                                description=req.description,
                                mandatory=req.mandatory,
                            )
                        )
                mapping[code] = row
            await sys_session.flush()
        return mapping

    async def list_partners(
        self,
        *,
        jurisdiction_pathway: str = "FreeZone",
        licence_category: str = "Technology",
        is_uae_resident_founder: bool = False,
    ) -> list[BankingPartnerSummary]:
        """Return partner capabilities & 13-category requirements for each configured adapter."""
        await self.sync_partner_catalog()
        summaries: list[BankingPartnerSummary] = []
        for adapter in BANKING_ADAPTER_REGISTRY.values():
            reqs: list[BankingPartnerRequirement] = adapter.get_requirements(
                jurisdiction_pathway=jurisdiction_pathway,
                licence_category=licence_category,
                is_uae_resident_founder=is_uae_resident_founder,
            )
            summaries.append(
                BankingPartnerSummary(
                    capabilities=adapter.capability_metadata(),
                    requirements=reqs,
                )
            )
        return summaries

    async def create_financial_projections(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        request: CreateProjectionsRequest,
    ) -> PersistedFinancialProjectionResponse:
        """Compute deterministic 12-month financials & persist with assumption source tags."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        model = calculate_financial_projections(request.assumptions)

        plan_orm = BusinessPlan(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            title=request.title[:255],
            executive_summary=(
                f"Year-1 modeled revenue AED {model.annual_revenue_aed:,.0f}; "
                f"Operating expenses AED {model.annual_operating_expenses_aed:,.0f}."
            ),
            version=1,
        )
        session.add(plan_orm)
        await session.flush()

        proj_orm = FinancialProjection(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            business_plan_id=plan_orm.id,
            currency="AED",
            projection_months=12,
            projected_annual_revenue=model.annual_revenue_aed,
            projected_annual_expenses=model.annual_operating_expenses_aed,
            assumptions_json=model.assumptions.model_dump(mode="json"),
            assumption_sources_json=dict(model.assumptions.assumption_sources),
            monthly_breakdown_json=[m.model_dump(mode="json") for m in model.monthly],
        )
        session.add(proj_orm)
        await session.flush()

        return PersistedFinancialProjectionResponse(
            projection_id=proj_orm.id,
            business_plan_id=plan_orm.id,
            workspace_id=workspace_id,
            model=model,
            created_at=proj_orm.created_at,
        )

    async def update_projection_assumptions(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        projection_id: uuid.UUID,
        request: EditAssumptionsRequest,
    ) -> PersistedFinancialProjectionResponse:
        """Apply founder assumption overrides cleanly (`user_provided`) & recalculate totals."""
        proj_orm = (
            await session.execute(
                select(FinancialProjection).where(
                    FinancialProjection.tenant_id == tenant_id,
                    FinancialProjection.id == projection_id,
                )
            )
        ).scalar_one_or_none()
        if proj_orm is None:
            raise NotFoundError("Financial projection not found in active tenant scope.")

        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=proj_orm.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        current_assumptions = FinancialAssumptions.model_validate(proj_orm.assumptions_json)
        updated_assumptions = current_assumptions.with_user_edits(request.overrides)
        model = calculate_financial_projections(updated_assumptions)

        proj_orm.projected_annual_revenue = model.annual_revenue_aed
        proj_orm.projected_annual_expenses = model.annual_operating_expenses_aed
        proj_orm.assumptions_json = model.assumptions.model_dump(mode="json")
        proj_orm.assumption_sources_json = dict(model.assumptions.assumption_sources)
        proj_orm.monthly_breakdown_json = [m.model_dump(mode="json") for m in model.monthly]

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=proj_orm.workspace_id,
                action="financial_assumptions_updated",
                resource_type="financial_projection",
                resource_id=str(proj_orm.id),
                details_redacted={
                    "edited_fields": list(request.overrides.keys()),
                    "annual_revenue_aed": model.annual_revenue_aed,
                    "annual_net_profit_loss_aed": model.annual_net_profit_loss_aed,
                },
            )
        )
        await session.flush()
        return PersistedFinancialProjectionResponse(
            projection_id=proj_orm.id,
            business_plan_id=proj_orm.business_plan_id,
            workspace_id=proj_orm.workspace_id,
            model=model,
            created_at=proj_orm.created_at,
        )

    async def assess_and_build_package(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        request: AssessReadinessRequest,
    ) -> BankingPackageResponse:
        """Evaluate 8 KYB criteria, compute 12-month financials, & generate 17-section plan."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        partners = await self.sync_partner_catalog()
        r_prof: BankingReadinessInputProfile = request.readiness_profile
        partner_row = partners.get(r_prof.partner_code) or partners["wio_business"]

        prof = (
            await session.execute(
                select(StartupProfile).where(
                    StartupProfile.tenant_id == tenant_id,
                    StartupProfile.workspace_id == workspace_id,
                )
            )
        ).scalar_one_or_none()
        reg_row = (
            await session.execute(
                select(RegistrationPayload)
                .where(
                    RegistrationPayload.tenant_id == tenant_id,
                    RegistrationPayload.workspace_id == workspace_id,
                )
                .order_by(RegistrationPayload.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

        readiness = evaluate_banking_readiness(r_prof)
        assumptions = request.assumptions or FinancialAssumptions(
            initial_capital_aed=r_prof.capital_aed
        )
        fin_model = calculate_financial_projections(assumptions)

        company_name = prof.company_name if prof else "UAE Expansion Venture"
        sector = prof.industry_sector if prof else r_prof.business_sector
        trade_name = (
            reg_row.trade_name_candidates[0]
            if reg_row and reg_row.trade_name_candidates
            else company_name
        )
        target_auth = reg_row.target_authority if reg_row else r_prof.target_authority
        legal_form = (
            str(reg_row.moa_inputs.get("entity_legal_form", f"{target_auth} Entity"))
            if reg_row and reg_row.moa_inputs
            else f"{target_auth} Corporate Entity"
        )
        activity_titles = (
            [str(a.get("title", sector)) for a in reg_row.activity_codes]
            if reg_row and reg_row.activity_codes
            else [sector]
        )

        plan: BankReadyBusinessPlan = generate_17_section_business_plan(
            company_name=company_name,
            industry_sector=sector,
            business_description=(
                prof.metadata_json.get("business_description", "") if prof else ""
            ),
            entity_legal_form=legal_form,
            target_authority=target_auth,
            jurisdiction_pathway=r_prof.jurisdiction_pathway,
            trade_name=trade_name,
            founders_summary=[prof.founders_summary_redacted]
            if prof and prof.founders_summary_redacted
            else [],
            activity_titles=activity_titles,
            expected_counterparties=r_prof.expected_counterparties,
            recommended_banks=readiness.recommended_partners,
            financials=fin_model,
            source_of_funds_notes=request.source_of_funds_notes,
        )

        plan_orm = BusinessPlan(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            title=plan.title[:255],
            executive_summary=plan.markdown,
            version=1,
        )
        session.add(plan_orm)
        await session.flush()

        proj_orm = FinancialProjection(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            business_plan_id=plan_orm.id,
            currency="AED",
            projection_months=12,
            projected_annual_revenue=fin_model.annual_revenue_aed,
            projected_annual_expenses=fin_model.annual_operating_expenses_aed,
            assumptions_json=fin_model.assumptions.model_dump(mode="json"),
            assumption_sources_json=dict(fin_model.assumptions.assumption_sources),
            monthly_breakdown_json=[m.model_dump(mode="json") for m in fin_model.monthly],
        )
        session.add(proj_orm)

        assess_orm = BankingReadinessAssessment(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            partner_id=partner_row.id,
            readiness_score=readiness.readiness_score,
            missing_items=readiness.missing_items,
            summary_notes=plan.sections["15. Source-of-Funds Explanation"],
            dimension_scores_json=[d.model_dump(mode="json") for d in readiness.dimensions],
            score_methodology_disclaimer=readiness.score_methodology_disclaimer,
        )
        session.add(assess_orm)

        pkg_orm = BankingPackage(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            partner_id=partner_row.id,
            business_plan_id=plan_orm.id,
            kyc_checklist_snapshot=[r.description for r in readiness.requirements],
            hitl_approved=False,
            submission_status="awaiting_hitl_approval",
            is_sandbox=True,
            approved_partner_integration=True,
            transaction_execution_blocked=True,
        )
        session.add(pkg_orm)
        await session.flush()

        return BankingPackageResponse(
            package_id=pkg_orm.id,
            assessment_id=assess_orm.id,
            business_plan_id=plan_orm.id,
            projection_id=proj_orm.id,
            workspace_id=workspace_id,
            partner_code=partner_row.partner_code,
            readiness_report=readiness,
            business_plan=plan,
            financial_model=fin_model,
            hitl_approved=False,
            approved_partner_integration=True,
            transaction_execution_blocked=True,
            submission_status=pkg_orm.submission_status,
        )

    async def export_latest_business_plan_pdf(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
    ) -> tuple[bytes, str]:
        """Render the workspace's latest 17-section business plan to PDF."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="view",
        )
        plan_orm = (
            await session.execute(
                select(BusinessPlan)
                .where(
                    BusinessPlan.tenant_id == tenant_id,
                    BusinessPlan.workspace_id == workspace_id,
                )
                .order_by(BusinessPlan.created_at.desc())
                .limit(1)
            )
        ).scalar_one_or_none()
        if plan_orm is None:
            raise NotFoundError("No business plan found for this workspace.")

        # Reconstruct 17 sections from persisted markdown cleanly
        sections: dict[str, str] = {}
        current_key: str | None = None
        buf: list[str] = []
        for line in plan_orm.executive_summary.splitlines():
            if line.startswith("## "):
                if current_key is not None:
                    sections[current_key] = "\n".join(buf).strip()
                current_key = line[3:].strip()
                buf = []
            elif current_key is not None:
                buf.append(line)
        if current_key is not None:
            sections[current_key] = "\n".join(buf).strip()

        from app.banking.business_plan import REQUIRED_17_SECTIONS

        for heading in REQUIRED_17_SECTIONS:
            sections.setdefault(heading, "Prepared in companion business plan document.")

        pdf_bytes = render_business_plan_pdf_bytes(
            BankReadyBusinessPlan(
                title=plan_orm.title,
                sections=sections,
                markdown=plan_orm.executive_summary,
            )
        )
        return pdf_bytes, f"business_plan_{workspace_id}.pdf"

    async def approve_banking_package(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        package_id: uuid.UUID,
        request: ApproveBankingPackageRequest,
    ) -> dict[str, object]:
        """Record explicit HITL authorization & partner integration flag prior to submission."""
        if not request.authorized_by_user:
            raise ValidationError("Explicit `authorized_by_user=True` confirmation is required.")

        pkg = (
            await session.execute(
                select(BankingPackage).where(
                    BankingPackage.tenant_id == tenant_id,
                    BankingPackage.id == package_id,
                )
            )
        ).scalar_one_or_none()
        if pkg is None:
            raise NotFoundError("Banking package not found in active tenant scope.")

        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=pkg.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        now = datetime.now(UTC)
        pkg.hitl_approved = True
        pkg.approved_by_user_id = user_id
        pkg.approved_at = now
        pkg.approved_partner_integration = request.approved_partner_integration
        pkg.submission_status = "hitl_approved_ready_for_sandbox"
        pkg.transaction_execution_blocked = True

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=pkg.workspace_id,
                action="banking_package_hitl_approved",
                resource_type="banking_package",
                resource_id=str(pkg.id),
                details_redacted={
                    "approved_partner_integration": pkg.approved_partner_integration,
                    "transaction_execution_blocked": True,
                },
                notes=request.notes[:500] or "Explicit HITL authorization recorded.",
            )
        )
        await session.flush()
        return {
            "package_id": str(pkg.id),
            "hitl_approved": pkg.hitl_approved,
            "approved_partner_integration": pkg.approved_partner_integration,
            "submission_status": pkg.submission_status,
            "approved_at": now.isoformat(),
        }

    async def submit_banking_package(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        package_id: uuid.UUID,
        request: SubmitBankingPackageRequest,
    ) -> SubmitBankingPackageResponse:
        """Submit package ONLY via approved sandbox adapter after re-checking HITL & no transactions."""
        if request.initiate_transaction:
            raise AuthorizationError(
                "AUTOMATED_TRANSACTION_PROHIBITED: Financial transactions must never execute automatically."
            )

        pkg = (
            await session.execute(
                select(BankingPackage).where(
                    BankingPackage.tenant_id == tenant_id,
                    BankingPackage.id == package_id,
                )
            )
        ).scalar_one_or_none()
        if pkg is None:
            raise NotFoundError("Banking package not found in active tenant scope.")

        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=pkg.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )

        # Look up partner code safely via system_session
        async with self._db.system_session() as sys_sess:
            partner = (
                await sys_sess.execute(
                    select(BankingPartner).where(BankingPartner.id == pkg.partner_id)
                )
            ).scalar_one()

        adapter = get_banking_adapter(partner.partner_code)
        submission = await adapter.submit_sandbox_application(
            package_id=pkg.id,
            hitl_approved=pkg.hitl_approved,
            approved_partner_integration=pkg.approved_partner_integration,
            initiate_transaction=request.initiate_transaction,
            settings=self._settings,
            payload_summary_redacted=redact_sensitive_value(
                {
                    "workspace_id": str(pkg.workspace_id),
                    "checklist_items": len(pkg.kyc_checklist_snapshot),
                }
            ),
        )

        pkg.submission_status = submission.submission_status
        pkg.partner_reference_id = submission.partner_reference_id

        log_row = BankingIntegrationLog(
            tenant_id=tenant_id,
            package_id=pkg.id,
            partner_id=partner.id,
            idempotency_key=f"pkg-{pkg.id}-{partner.partner_code}",
            direction="outbound",
            endpoint=f"{partner.api_base_url or 'sandbox'}/applications",
            http_status=202,
            request_summary_redacted={
                "package_id": str(pkg.id),
                "partner_code": partner.partner_code,
                "transaction_execution_blocked": True,
            },
            response_summary_redacted=submission.model_dump(mode="json"),
            is_sandbox=True,
        )
        session.add(log_row)
        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=pkg.workspace_id,
                action="banking_package_sandbox_submitted",
                resource_type="banking_package",
                resource_id=str(pkg.id),
                details_redacted={
                    "partner_code": partner.partner_code,
                    "partner_reference_id": submission.partner_reference_id,
                    "is_sandbox": True,
                },
                notes=request.notes[:500] or "Submitted banking package to sandbox adapter.",
            )
        )
        await session.flush()

        return SubmitBankingPackageResponse(
            package_id=pkg.id,
            submission=submission,
            log_id=log_row.id,
        )
