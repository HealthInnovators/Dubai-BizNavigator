"""Application service for Phase 12 Compliance Assessments, Calendar Notifications & Change Impact."""

from __future__ import annotations

import asyncio
import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.compliance.assessment_engine import (
    ComplianceAssessmentProfile,
    ComplianceDomainReport,
    evaluate_compliance_obligations,
)
from app.compliance.calendar import ComplianceCalendarEntry, generate_workspace_compliance_calendar
from app.compliance.change_management import evaluate_regulatory_change_impact
from app.compliance.rules import ComplianceRuleConfig, verify_current_official_rules
from app.core.config import Settings
from app.database.session import DatabaseManager
from app.integrations.email import EmailDeliveryPort
from app.models.compliance import (
    ComplianceAssessment,
    ComplianceDeadline,
    ComplianceRequirement,
    RegulatoryAlert,
)
from app.models.identity import AuditLog, User
from app.models.workspace import JurisdictionPreference, StartupProfile, Workspace
from app.repositories.vector_store import RegulatoryVectorRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.compliance import (
    CalendarNotificationDispatchResponse,
    EvaluateRegulatoryChangeRequest,
    EvaluateRegulatoryChangeResponse,
    PersistedComplianceAssessmentSummary,
    RunComplianceAssessmentRequest,
    WorkspaceCalendarItemResponse,
    WorkspaceComplianceAssessmentResponse,
)


class UAEComplianceService:
    """Orchestrates verified tax/regulatory evaluations, workspace calendars & change alerts."""

    def __init__(
        self,
        *,
        settings: Settings,
        database: DatabaseManager,
        email_delivery: EmailDeliveryPort,
    ) -> None:
        self._settings = settings
        self._db = database
        self._email = email_delivery

    async def assess_workspace_compliance(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        request: RunComplianceAssessmentRequest,
    ) -> WorkspaceComplianceAssessmentResponse:
        """Verify official sources, evaluate 6 domains, & persist versioned assessments/calendar."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        prof = request.profile
        sector = ", ".join(prof.business_activities) or "Commercial"
        async with self._db.system_session() as sys_session:
            vec_repo = RegulatoryVectorRepository(sys_session)
            verification = await verify_current_official_rules(
                jurisdiction=prof.jurisdiction,
                sector=sector,
                settings=self._settings,
                vector_repo=vec_repo,
            )

        report: ComplianceDomainReport = evaluate_compliance_obligations(
            prof,
            rules=request.rules or ComplianceRuleConfig(),
            official_verification=verification,
        )

        # Compute next version without deleting or mutating prior assessment rows
        max_ver = (
            await session.execute(
                select(func.max(ComplianceAssessment.assessment_version)).where(
                    ComplianceAssessment.tenant_id == tenant_id,
                    ComplianceAssessment.workspace_id == workspace_id,
                )
            )
        ).scalar_one_or_none()
        next_version = int(max_ver or 0) + 1

        domain_specs: list[tuple[str, str, str, str, str, dict[str, Any]]] = [
            (
                "corporate_tax",
                "UAE Federal Tax Authority",
                "UAE Corporate Tax Registration & Return",
                report.corporate_tax.official_source_url,
                report.corporate_tax.explanation,
                report.corporate_tax.model_dump(mode="json"),
            ),
            (
                "vat",
                "UAE Federal Tax Authority",
                f"UAE VAT ({report.vat.status})",
                report.vat.official_source_url,
                report.vat.explanation,
                report.vat.model_dump(mode="json"),
            ),
            (
                "ubo",
                report.ubo.authority,
                report.ubo.title,
                report.ubo.official_source_url,
                report.ubo.notes,
                report.ubo.model_dump(mode="json"),
            ),
            (
                "aml_kyc",
                report.aml_kyc.authority,
                report.aml_kyc.title,
                report.aml_kyc.official_source_url,
                report.aml_kyc.notes,
                report.aml_kyc.model_dump(mode="json"),
            ),
            (
                "esr",
                report.esr.authority,
                report.esr.title,
                report.esr.official_source_url,
                report.esr.notes,
                report.esr.model_dump(mode="json"),
            ),
            (
                "licensing",
                report.licensing_and_post_incorporation.authority,
                report.licensing_and_post_incorporation.title,
                report.licensing_and_post_incorporation.official_source_url,
                report.licensing_and_post_incorporation.notes,
                report.licensing_and_post_incorporation.model_dump(mode="json"),
            ),
        ]

        cit_urls = [c.url for c in report.citations]
        persisted: list[PersistedComplianceAssessmentSummary] = []
        req_id_by_cat: dict[str, uuid.UUID] = {}

        for cat, auth, title, src_url, notes, details in domain_specs:
            req_orm = ComplianceRequirement(
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                code=f"{cat.upper()}_V{next_version}",
                authority=auth,
                title=title[:255],
                category=cat,
                mandatory=cat in {"corporate_tax", "ubo", "licensing"}
                or (cat == "vat" and report.vat.status == "MANDATORY_REGISTRATION"),
            )
            session.add(req_orm)
            await session.flush()
            req_id_by_cat[cat] = req_orm.id

            assess_orm = ComplianceAssessment(
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                requirement_id=req_orm.id,
                status="verified_official_sources",
                citation_urls=list(dict.fromkeys([src_url, *cit_urls])),
                notes=notes,
                assessment_version=next_version,
                domain_category=cat,
                details_json=details,
                official_verified=True,
                is_historical_preserved=True,
            )
            session.add(assess_orm)
            await session.flush()
            persisted.append(
                PersistedComplianceAssessmentSummary(
                    assessment_id=assess_orm.id,
                    requirement_id=req_orm.id,
                    workspace_id=workspace_id,
                    domain_category=cat,
                    assessment_version=next_version,
                    status=assess_orm.status,
                    official_verified=assess_orm.official_verified,
                    is_historical_preserved=assess_orm.is_historical_preserved,
                    citation_urls=assess_orm.citation_urls,
                    notes=assess_orm.notes,
                    details_json=assess_orm.details_json,
                    assessed_at=assess_orm.assessed_at,
                )
            )

        cal_entries: list[ComplianceCalendarEntry] = generate_workspace_compliance_calendar(report)
        if request.regenerate_calendar:
            for item in cal_entries:
                session.add(
                    ComplianceDeadline(
                        tenant_id=tenant_id,
                        workspace_id=workspace_id,
                        requirement_id=req_id_by_cat.get(item.category),
                        title=item.code[:255],
                        due_date=item.due_date,
                        status=item.status,
                        requirement_text=item.requirement,
                        responsible_party=item.responsible_party,
                        applicable_authority=item.applicable_authority,
                        evidence_source_url=item.evidence_source,
                        reminder_schedule=item.reminder_schedule,
                        notify_email=item.notify_email,
                        notify_in_app=item.notify_in_app,
                    )
                )

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=workspace_id,
                action="compliance_assessment_completed",
                resource_type="workspace",
                resource_id=str(workspace_id),
                details_redacted={
                    "assessment_version": next_version,
                    "vat_status": report.vat.status,
                    "ct_rate": report.corporate_tax.applicable_tax_rate,
                    "qfzp_eligible": report.corporate_tax.qfzp_eligible,
                },
            )
        )
        await session.flush()

        return WorkspaceComplianceAssessmentResponse(
            workspace_id=workspace_id,
            assessment_version=next_version,
            report=report,
            persisted_assessments=persisted,
            calendar_entries=cal_entries,
        )

    async def list_assessments(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
    ) -> list[PersistedComplianceAssessmentSummary]:
        """List all current and historical compliance assessments preserved for workspace."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="view",
        )
        rows = (
            (
                await session.execute(
                    select(ComplianceAssessment)
                    .where(
                        ComplianceAssessment.tenant_id == tenant_id,
                        ComplianceAssessment.workspace_id == workspace_id,
                    )
                    .order_by(
                        ComplianceAssessment.assessment_version.desc(),
                        ComplianceAssessment.assessed_at.desc(),
                    )
                )
            )
            .scalars()
            .all()
        )
        return [
            PersistedComplianceAssessmentSummary(
                assessment_id=a.id,
                requirement_id=a.requirement_id,
                workspace_id=a.workspace_id,
                domain_category=a.domain_category,
                assessment_version=a.assessment_version,
                status=a.status,
                official_verified=a.official_verified,
                is_historical_preserved=a.is_historical_preserved,
                citation_urls=list(a.citation_urls),
                notes=a.notes,
                details_json=dict(a.details_json),
                assessed_at=a.assessed_at,
            )
            for a in rows
        ]

    async def list_calendar(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
    ) -> list[WorkspaceCalendarItemResponse]:
        """List workspace compliance calendar obligations sorted by due date."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="view",
        )
        rows = (
            (
                await session.execute(
                    select(ComplianceDeadline)
                    .where(
                        ComplianceDeadline.tenant_id == tenant_id,
                        ComplianceDeadline.workspace_id == workspace_id,
                    )
                    .order_by(ComplianceDeadline.due_date.asc())
                )
            )
            .scalars()
            .all()
        )
        return [
            WorkspaceCalendarItemResponse(
                deadline_id=d.id,
                workspace_id=d.workspace_id,
                requirement_id=d.requirement_id,
                title=d.title,
                requirement_text=d.requirement_text or d.title,
                responsible_party=d.responsible_party,
                due_date=d.due_date,
                status=d.status,
                applicable_authority=d.applicable_authority,
                evidence_source_url=d.evidence_source_url,
                reminder_schedule=list(d.reminder_schedule),
                notify_email=d.notify_email,
                notify_in_app=d.notify_in_app,
                last_notified_at=d.last_notified_at,
            )
            for d in rows
        ]

    async def dispatch_calendar_notifications(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        reference_date: date | None = None,
    ) -> CalendarNotificationDispatchResponse:
        """Emit email and in-app notifications for deadlines within configured reminder windows."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        today = reference_date or date.today()
        user_row = (
            await session.execute(
                select(User).where(User.tenant_id == tenant_id, User.id == user_id)
            )
        ).scalar_one_or_none()
        recipient_email = user_row.email if user_row else f"founder@{tenant_id}.invalid"

        deadlines = (
            (
                await session.execute(
                    select(ComplianceDeadline).where(
                        ComplianceDeadline.tenant_id == tenant_id,
                        ComplianceDeadline.workspace_id == workspace_id,
                        ComplianceDeadline.status != "completed",
                    )
                )
            )
            .scalars()
            .all()
        )

        emails_sent = 0
        in_app_created = 0
        notified_titles: list[str] = []
        now = datetime.now(UTC)

        for d in deadlines:
            days_until = (d.due_date - today).days
            max_window = max(d.reminder_schedule) if d.reminder_schedule else 30
            if days_until <= max_window:
                if d.notify_email:
                    await asyncio.to_thread(
                        self._email.send_compliance_reminder,
                        recipient=recipient_email,
                        tenant_id=str(tenant_id),
                        subject=f"Compliance Reminder: {d.title} due {d.due_date.isoformat()}",
                        deadline_reference=str(d.id),
                    )
                    emails_sent += 1
                if d.notify_in_app:
                    session.add(
                        RegulatoryAlert(
                            tenant_id=tenant_id,
                            workspace_id=workspace_id,
                            authority=d.applicable_authority,
                            change_summary=(
                                f"Upcoming deadline ({d.due_date.isoformat()}): "
                                f"{d.requirement_text or d.title}"
                            ),
                            effective_date=d.due_date,
                            source_url=d.evidence_source_url or "https://tax.gov.ae/",
                            change_category="compliance_deadline_reminder",
                            significance="reminder",
                            review_required=False,
                            review_status="in_app_notification",
                            preserves_approved_payloads=True,
                            preserves_prior_assessments=True,
                        )
                    )
                    in_app_created += 1
                d.last_notified_at = now
                notified_titles.append(d.title)

        await session.flush()
        return CalendarNotificationDispatchResponse(
            workspace_id=workspace_id,
            deadlines_checked=len(deadlines),
            emails_sent=emails_sent,
            in_app_alerts_created=in_app_created,
            notified_deadline_titles=notified_titles,
        )

    async def evaluate_regulatory_change_for_tenant(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        request: EvaluateRegulatoryChangeRequest,
    ) -> EvaluateRegulatoryChangeResponse:
        """Execute 7-step Regulatory Change Management preserving all previous ComplianceAssessments."""
        ws_rows = (
            (await session.execute(select(Workspace).where(Workspace.tenant_id == tenant_id)))
            .scalars()
            .all()
        )
        prof_rows = (
            (
                await session.execute(
                    select(StartupProfile).where(StartupProfile.tenant_id == tenant_id)
                )
            )
            .scalars()
            .all()
        )
        pref_rows = (
            (
                await session.execute(
                    select(JurisdictionPreference).where(
                        JurisdictionPreference.tenant_id == tenant_id
                    )
                )
            )
            .scalars()
            .all()
        )
        prior_count = (
            await session.execute(
                select(func.count(ComplianceAssessment.id)).where(
                    ComplianceAssessment.tenant_id == tenant_id
                )
            )
        ).scalar_one()

        prof_by_ws = {p.workspace_id: p for p in prof_rows}
        pref_by_ws = {p.workspace_id: p for p in pref_rows}

        candidates: list[tuple[str, ComplianceAssessmentProfile]] = []
        for ws in ws_rows:
            p = prof_by_ws.get(ws.id)
            pr = pref_by_ws.get(ws.id)
            meta = p.metadata_json if p else {}
            rev = float(meta.get("expected_annual_revenue_aed") or 400_000.0)
            jur = (pr.preferred_authority if pr and pr.preferred_authority else "DIC") or "DIC"
            sec = p.industry_sector if p else "Commercial"
            candidates.append(
                (
                    str(ws.id),
                    ComplianceAssessmentProfile(
                        legal_structure="Mainland LLC"
                        if "det" in jur.lower()
                        else "FreeZone FZ-LLC",
                        jurisdiction=jur,
                        business_activities=[sec],
                        expected_annual_revenue_aed=rev,
                    ),
                )
            )

        evaluation = evaluate_regulatory_change_impact(
            authority=request.authority,
            title=request.title,
            change_summary=request.change_summary,
            source_url=request.source_url,
            effective_date=request.effective_date,
            candidate_workspaces=candidates,
        )

        created_ids: list[uuid.UUID] = []
        for ws_id_str in evaluation.affected_workspace_ids:
            alert = RegulatoryAlert(
                tenant_id=tenant_id,
                workspace_id=uuid.UUID(ws_id_str),
                authority=request.authority,
                change_summary=evaluation.alert_summary,
                effective_date=request.effective_date,
                source_url=request.source_url,
                change_category=evaluation.affected_regulations[0],
                significance=evaluation.potential_impact_level,
                review_required=True,
                review_status="pending_review",
                preserves_approved_payloads=True,
                potential_consequences=evaluation.potential_consequences,
                affected_regulations=list(evaluation.affected_regulations),
                preserves_prior_assessments=True,
            )
            session.add(alert)
            await session.flush()
            created_ids.append(alert.id)

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                action="regulatory_change_impact_evaluated",
                resource_type="regulatory_change",
                resource_id=request.authority,
                details_redacted={
                    "affected_regulations": list(evaluation.affected_regulations),
                    "alerts_created_count": len(created_ids),
                    "prior_assessments_preserved": int(prior_count),
                },
            )
        )
        await session.flush()

        return EvaluateRegulatoryChangeResponse(
            evaluation=evaluation,
            alerts_created=created_ids,
            prior_assessments_preserved_count=int(prior_count),
        )
