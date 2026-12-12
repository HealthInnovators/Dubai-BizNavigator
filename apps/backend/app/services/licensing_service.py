"""Application service for Phase 9 intake save/resume, weighted analysis, & approval gate."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.controls import CircuitBreaker
from app.core.config import Settings
from app.core.exceptions import NotFoundError, ValidationError
from app.core.logging import redact_sensitive_value
from app.licensing.intake import BusinessIntakeProfile
from app.licensing.scoring_engine import LicensingAnalysisReport, evaluate_licensing_options
from app.models.identity import AuditLog
from app.models.licensing import JurisdictionOption, LicensingCostEstimate, LicensingRecommendation
from app.models.workspace import BusinessActivity, JurisdictionPreference, StartupProfile
from app.regulatory.research_workflow import run_regulatory_research_workflow
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.licensing import (
    AnalyzeLicensingRequest,
    LicensingRecommendationDecisionRequest,
    PersistedLicensingRecommendationResponse,
    SavedIntakeResponse,
)


class LicensingAdvisoryService:
    """Coordinates draft intake persistence, grounded rule retrieval, scoring & Gate 1 records."""

    def __init__(self, *, settings: Settings) -> None:
        self._settings = settings

    async def save_intake_profile(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        intake: BusinessIntakeProfile,
    ) -> SavedIntakeResponse:
        """Save or update an incomplete or complete 18-field business profile for later resume."""
        ws_repo = WorkspaceRepository(session, tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        is_complete, pct, missing = intake.compute_completion()
        safe_meta = redact_sensitive_value(intake.model_dump(mode="json"))

        stmt = select(StartupProfile).where(
            StartupProfile.tenant_id == tenant_id,
            StartupProfile.workspace_id == workspace_id,
        )
        profile = (await session.execute(stmt)).scalar_one_or_none()
        rev_summary = " ".join(
            p for p in (intake.revenue_model, intake.saas_or_marketplace_model) if p
        )
        office_pref = intake.office_requirements

        if profile is None:
            profile = StartupProfile(
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                company_name=intake.proposed_company_name or "Draft UAE Venture",
                industry_sector=intake.industry_sector or "Pending",
                revenue_model=rev_summary or "Pending",
                uae_local_trade=intake.uae_local_market_required,
                visa_quota_needed=intake.visa_requirements,
                office_preference=office_pref,
                founders_summary_redacted=str(
                    redact_sensitive_value(f"{len(intake.shareholding_structure)} shareholder(s)")
                ),
                metadata_json=safe_meta,
                is_complete=is_complete,
                completion_percentage=pct,
                last_saved_step=intake.last_saved_step,
            )
            session.add(profile)
        else:
            profile.company_name = intake.proposed_company_name or "Draft UAE Venture"
            profile.industry_sector = intake.industry_sector or "Pending"
            profile.revenue_model = rev_summary or "Pending"
            profile.uae_local_trade = intake.uae_local_market_required
            profile.visa_quota_needed = intake.visa_requirements
            profile.office_preference = office_pref
            profile.metadata_json = safe_meta
            profile.is_complete = is_complete
            profile.completion_percentage = pct
            profile.last_saved_step = intake.last_saved_step

        if intake.business_activity.strip():
            act_stmt = select(BusinessActivity).where(
                BusinessActivity.tenant_id == tenant_id,
                BusinessActivity.workspace_id == workspace_id,
                BusinessActivity.is_primary.is_(True),
            )
            act = (await session.execute(act_stmt)).scalar_one_or_none()
            if act is None:
                session.add(
                    BusinessActivity(
                        tenant_id=tenant_id,
                        workspace_id=workspace_id,
                        activity_name=intake.business_activity.strip(),
                        is_primary=True,
                        description=intake.business_description[:500],
                    )
                )
            else:
                act.activity_name = intake.business_activity.strip()
                act.description = intake.business_description[:500]

        pref_stmt = select(JurisdictionPreference).where(
            JurisdictionPreference.tenant_id == tenant_id,
            JurisdictionPreference.workspace_id == workspace_id,
        )
        pref = (await session.execute(pref_stmt)).scalar_one_or_none()
        if pref is None:
            session.add(
                JurisdictionPreference(
                    tenant_id=tenant_id,
                    workspace_id=workspace_id,
                    requires_mainland_direct_trade=intake.uae_local_market_required,
                    requires_gov_tender_eligibility=intake.requires_gov_tenders,
                )
            )
        else:
            pref.requires_mainland_direct_trade = intake.uae_local_market_required
            pref.requires_gov_tender_eligibility = intake.requires_gov_tenders

        await session.flush()
        return SavedIntakeResponse(
            workspace_id=workspace_id,
            tenant_id=tenant_id,
            profile=intake,
            is_complete=is_complete,
            completion_percentage=pct,
            missing_fields=missing,
            last_saved_step=intake.last_saved_step,
            updated_at=profile.updated_at,
        )

    async def load_intake_profile(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
    ) -> SavedIntakeResponse:
        """Resume a previously saved incomplete or complete intake profile."""
        ws_repo = WorkspaceRepository(session, tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="view",
        )
        stmt = select(StartupProfile).where(
            StartupProfile.tenant_id == tenant_id,
            StartupProfile.workspace_id == workspace_id,
        )
        profile = (await session.execute(stmt)).scalar_one_or_none()
        if profile is None:
            raise NotFoundError("No saved business intake found for this workspace.")
        parsed = (
            BusinessIntakeProfile.model_validate(profile.metadata_json)
            if profile.metadata_json
            else BusinessIntakeProfile(
                proposed_company_name=profile.company_name,
                industry_sector=profile.industry_sector,
                uae_local_market_required=profile.uae_local_trade,
                visa_requirements=profile.visa_quota_needed,
            )
        )
        is_complete, pct, missing = parsed.compute_completion()
        return SavedIntakeResponse(
            workspace_id=workspace_id,
            tenant_id=tenant_id,
            profile=parsed,
            is_complete=is_complete,
            completion_percentage=pct,
            missing_fields=missing,
            last_saved_step=profile.last_saved_step,
            updated_at=profile.updated_at,
        )

    async def analyze_and_persist(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        request: AnalyzeLicensingRequest,
    ) -> PersistedLicensingRecommendationResponse:
        """Retrieve current authority rules, compute weighted scores, and persist versioned matrix."""
        if request.intake_override is not None:
            saved = await self.save_intake_profile(
                session=session,
                tenant_id=tenant_id,
                user_id=user_id,
                role_name=role_name,
                workspace_id=workspace_id,
                intake=request.intake_override,
            )
            intake = saved.profile
        else:
            loaded = await self.load_intake_profile(
                session=session,
                tenant_id=tenant_id,
                user_id=user_id,
                role_name=role_name,
                workspace_id=workspace_id,
            )
            intake = loaded.profile

        # Retrieve current authority rules & official citations cleanly via Phase 8 workflow
        reg_findings = await run_regulatory_research_workflow(
            question=(
                f"{intake.industry_sector} {intake.business_activity} "
                f"{'mainland' if intake.uae_local_market_required else 'freezone'}"
            ),
            sector=intake.industry_sector or intake.saas_or_marketplace_model or "commercial",
            jurisdictions=[
                "Dubai DET",
                "DMCC",
                "DIFC",
                "Dubai Internet City",
                "IFZA",
                "Dubai CommerCity",
            ],
            uae_local_trade=intake.uae_local_market_required,
            settings=self._settings,
            circuit_breaker=CircuitBreaker(name="licensing_strategist_reg"),
        )

        report = evaluate_licensing_options(
            intake,
            weights=request.weights,
            citations=reg_findings.verified_citations,
        )

        max_ver_stmt = select(func.max(LicensingRecommendation.recommendation_version)).where(
            LicensingRecommendation.tenant_id == tenant_id,
            LicensingRecommendation.workspace_id == workspace_id,
        )
        max_ver = (await session.execute(max_ver_stmt)).scalar_one_or_none() or 0
        next_ver = int(max_ver) + 1

        top = report.option_evaluations[0]
        rec = LicensingRecommendation(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            pathway=report.recommended_pathway,
            recommended_authority=report.recommended_authority,
            licence_type=report.recommended_licence_type,
            visa_capacity=report.visa_capacity,
            mainland_trading_notes=report.trading_restrictions,
            source_urls=[c.url for c in report.supporting_citations] or [top.official_url],
            confidence_score=top.weighted_total_score,
            recommendation_version=next_ver,
            matrix_snapshot_json=report.model_dump(mode="json"),
        )
        session.add(rec)
        await session.flush()

        for opt in report.option_evaluations:
            session.add(
                JurisdictionOption(
                    tenant_id=tenant_id,
                    workspace_id=workspace_id,
                    recommendation_id=rec.id,
                    pathway=opt.jurisdiction_type,
                    authority_code=opt.option_code,
                    licence_track=opt.licence_type[:64],
                    score_out_of_100=opt.weighted_total_score,
                    foreign_ownership_pct=100,
                    mainland_restrictions=opt.trading_restrictions,
                )
            )
        for fee in top.fee_items:
            session.add(
                LicensingCostEstimate(
                    tenant_id=tenant_id,
                    recommendation_id=rec.id,
                    cost_item=f"[{fee.fee_source_type}] {fee.item_name}"[:150],
                    estimated_min_aed=fee.min_aed,
                    estimated_max_aed=fee.max_aed,
                    frequency=fee.frequency,
                )
            )
        await session.flush()

        return self._to_response(rec, report)

    async def record_founder_decision(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        recommendation_id: uuid.UUID,
        decision: LicensingRecommendationDecisionRequest,
    ) -> PersistedLicensingRecommendationResponse:
        """Persist explicit founder jurisdiction selection & audit log prior to registration."""
        stmt = select(LicensingRecommendation).where(
            LicensingRecommendation.tenant_id == tenant_id,
            LicensingRecommendation.id == recommendation_id,
        )
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if rec is None:
            raise NotFoundError("Licensing recommendation not found in tenant scope.")

        ws_repo = WorkspaceRepository(session, tenant_id)
        ws, _ = await ws_repo.check_workspace_access(
            workspace_id=rec.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )

        now = datetime.now(UTC)
        rec.selected_jurisdiction = decision.selected_jurisdiction.strip()
        rec.selected_licence_type = decision.selected_licence_type.strip()
        rec.user_decision = decision.user_decision
        rec.decision_by_user_id = user_id
        rec.decision_timestamp = now
        rec.decision_notes = decision.decision_notes[:2000]

        if decision.user_decision in {"approved", "selected_alternative"}:
            ws.current_gate_state = "jurisdiction_locked"
        else:
            ws.current_gate_state = "jurisdiction_changes_requested"

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=rec.workspace_id,
                action="licensing_recommendation_decided",
                resource_type="licensing_recommendation",
                resource_id=str(rec.id),
                details_redacted={
                    "selected_jurisdiction": rec.selected_jurisdiction,
                    "selected_licence_type": rec.selected_licence_type,
                    "user_decision": rec.user_decision,
                    "recommendation_version": rec.recommendation_version,
                    "decision_timestamp": now.isoformat(),
                },
                notes=decision.decision_notes[:500],
            )
        )
        await session.flush()

        report = LicensingAnalysisReport.model_validate(rec.matrix_snapshot_json)
        return self._to_response(rec, report)

    async def get_latest_recommendation(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
    ) -> PersistedLicensingRecommendationResponse:
        """Retrieve latest licensing recommendation & explicit founder approval state."""
        ws_repo = WorkspaceRepository(session, tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="view",
        )
        stmt = (
            select(LicensingRecommendation)
            .where(
                LicensingRecommendation.tenant_id == tenant_id,
                LicensingRecommendation.workspace_id == workspace_id,
            )
            .order_by(LicensingRecommendation.recommendation_version.desc())
            .limit(1)
        )
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if rec is None:
            raise NotFoundError("No licensing recommendation found for this workspace.")
        report = LicensingAnalysisReport.model_validate(rec.matrix_snapshot_json)
        return self._to_response(rec, report)

    async def assert_can_proceed_to_registration(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        workspace_id: uuid.UUID,
    ) -> LicensingRecommendation:
        """Enforce Gate 1 requirement: registration preparation blocked without approved choice."""
        stmt = (
            select(LicensingRecommendation)
            .where(
                LicensingRecommendation.tenant_id == tenant_id,
                LicensingRecommendation.workspace_id == workspace_id,
            )
            .order_by(LicensingRecommendation.recommendation_version.desc())
            .limit(1)
        )
        rec = (await session.execute(stmt)).scalar_one_or_none()
        if (
            rec is None
            or rec.user_decision not in {"approved", "selected_alternative"}
            or rec.decision_timestamp is None
            or not rec.selected_jurisdiction
        ):
            raise ValidationError(
                "Explicit founder selection and approval of jurisdiction and licence type is required before registration preparation."
            )
        return rec

    @staticmethod
    def _to_response(
        rec: LicensingRecommendation,
        report: LicensingAnalysisReport,
    ) -> PersistedLicensingRecommendationResponse:
        can_proceed = (
            rec.user_decision in {"approved", "selected_alternative"}
            and rec.decision_timestamp is not None
            and bool(rec.selected_jurisdiction)
        )
        return PersistedLicensingRecommendationResponse(
            recommendation_id=rec.id,
            workspace_id=rec.workspace_id,
            recommendation_version=rec.recommendation_version,
            recommended_authority=rec.recommended_authority,
            pathway=rec.pathway,
            licence_type=rec.licence_type,
            confidence_score=float(rec.confidence_score),
            selected_jurisdiction=rec.selected_jurisdiction,
            selected_licence_type=rec.selected_licence_type,
            user_decision=rec.user_decision,
            decision_timestamp=rec.decision_timestamp,
            can_proceed_to_registration=can_proceed,
            report=report,
            created_at=rec.created_at,
        )
