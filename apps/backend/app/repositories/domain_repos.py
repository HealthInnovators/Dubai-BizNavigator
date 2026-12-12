"""Tenant-scoped repositories for documents, licensing, compliance, banking, and memory."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import redact_sensitive_value
from app.models.banking import (
    BankingIntegrationLog,
    BankingPackage,
    BankingPartner,
    BankingReadinessAssessment,
)
from app.models.compliance import (
    ComplianceAssessment,
    ComplianceDeadline,
    ComplianceRequirement,
    RegulatoryAlert,
    RegulatorySource,
    RegulatoryUpdate,
)
from app.models.document import (
    BusinessPlan,
    Document,
    FinancialProjection,
    GeneratedArtifact,
    RegistrationPayload,
)
from app.models.licensing import (
    JurisdictionOption,
    LicensingCostEstimate,
    LicensingRecommendation,
)
from app.repositories.memory_repo import (
    MemoryGovernanceRepository as MemoryGovernanceRepository,
)


class DocumentRepository:
    """Manages S3 object metadata, generated artifacts, registration payloads, and plans."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def create_document(
        self,
        *,
        workspace_id: uuid.UUID,
        uploaded_by_user_id: uuid.UUID | None,
        document_type: str,
        file_name: str,
        content_type: str,
        byte_size: int,
        s3_bucket: str,
        s3_object_key: str,
        sha256_checksum: str,
        is_sensitive_kyc: bool = False,
        retention_days: int = 365,
    ) -> Document:
        """Persist document metadata pointing to AES-256 encrypted S3 storage."""
        doc = Document(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            uploaded_by_user_id=uploaded_by_user_id,
            document_type=document_type,
            file_name=file_name,
            content_type=content_type,
            byte_size=byte_size,
            s3_bucket=s3_bucket,
            s3_object_key=s3_object_key,
            sha256_checksum=sha256_checksum,
            encryption_alg="AES256",
            is_sensitive_kyc=is_sensitive_kyc,
            retention_until=datetime.now(UTC) + timedelta(days=retention_days),
        )
        self._session.add(doc)
        await self._session.flush()
        return doc

    async def get_document(self, document_id: uuid.UUID) -> Document | None:
        """Fetch tenant-scoped document metadata."""
        stmt = select(Document).where(
            Document.tenant_id == self._tenant_id,
            Document.id == document_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def record_artifact(
        self,
        *,
        workspace_id: uuid.UUID,
        vfs_path: str,
        artifact_type: str,
        document_id: uuid.UUID | None,
        sha256_checksum: str,
        version: int = 1,
    ) -> GeneratedArtifact:
        """Persist artifact linkage between VFS and S3 Document."""
        art = GeneratedArtifact(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            vfs_path=vfs_path,
            artifact_type=artifact_type,
            document_id=document_id,
            sha256_checksum=sha256_checksum,
            version=version,
        )
        self._session.add(art)
        await self._session.flush()
        return art

    async def save_registration_payload(
        self,
        *,
        workspace_id: uuid.UUID,
        target_authority: str,
        licence_category: str,
        licence_track: str,
        trade_name_candidates: list[str],
        activity_codes: list[dict[str, Any]],
        shareholding_structure: list[dict[str, Any]],
        moa_inputs: dict[str, Any],
    ) -> RegistrationPayload:
        """Persist registration payload prior to Gate 2 HITL authorization."""
        rec = RegistrationPayload(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            target_authority=target_authority,
            licence_category=licence_category,
            licence_track=licence_track,
            trade_name_candidates=trade_name_candidates,
            activity_codes=activity_codes,
            shareholding_structure=shareholding_structure,
            moa_inputs=moa_inputs,
            hitl_approved=False,
        )
        self._session.add(rec)
        await self._session.flush()
        return rec

    async def save_business_plan_with_projection(
        self,
        *,
        workspace_id: uuid.UUID,
        title: str,
        executive_summary: str,
        document_id: uuid.UUID | None,
        projected_annual_revenue: float,
        projected_annual_expenses: float,
        assumptions: dict[str, Any] | None = None,
    ) -> tuple[BusinessPlan, FinancialProjection]:
        """Persist bank-ready business plan and 12-month financial projections."""
        plan = BusinessPlan(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            document_id=document_id,
            title=title,
            executive_summary=executive_summary,
        )
        self._session.add(plan)
        await self._session.flush()

        proj = FinancialProjection(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            business_plan_id=plan.id,
            currency="AED",
            projection_months=12,
            projected_annual_revenue=projected_annual_revenue,
            projected_annual_expenses=projected_annual_expenses,
            assumptions_json=assumptions or {},
        )
        self._session.add(proj)
        await self._session.flush()
        return plan, proj


class LicensingRepository:
    """Tenant-scoped persistence for scored recommendations, options, and cost ranges."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def save_recommendation(
        self,
        *,
        workspace_id: uuid.UUID,
        pathway: str,
        recommended_authority: str,
        licence_type: str,
        visa_capacity: int,
        mainland_trading_notes: str,
        source_urls: list[str],
        min_aed: float,
        max_aed: float,
        confidence_score: float = 95.0,
    ) -> LicensingRecommendation:
        """Persist licensing recommendation, option, and AED cost range."""
        rec = LicensingRecommendation(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            pathway=pathway,
            recommended_authority=recommended_authority,
            licence_type=licence_type,
            visa_capacity=visa_capacity,
            mainland_trading_notes=mainland_trading_notes,
            source_urls=source_urls,
            confidence_score=confidence_score,
        )
        self._session.add(rec)
        await self._session.flush()

        opt = JurisdictionOption(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            recommendation_id=rec.id,
            pathway=pathway,
            authority_code=recommended_authority,
            licence_track=licence_type,
            score_out_of_100=confidence_score,
            mainland_restrictions=mainland_trading_notes,
        )
        cost = LicensingCostEstimate(
            tenant_id=self._tenant_id,
            recommendation_id=rec.id,
            cost_item="Initial Incorporation & Licence Fee Estimate",
            estimated_min_aed=min_aed,
            estimated_max_aed=max_aed,
            frequency="annual",
        )
        self._session.add_all([opt, cost])
        await self._session.flush()
        return rec


class ComplianceRepository:
    """Manages regulatory sources/updates, tenant alerts, requirements, and deadlines."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def upsert_source_and_update(
        self,
        *,
        source_key: str,
        authority: str,
        jurisdiction: str,
        official_url: str,
        title: str,
        summary: str,
        content_hash: str,
    ) -> RegulatoryUpdate:
        """Upsert regulatory portal source hash and append change update."""
        stmt = select(RegulatorySource).where(RegulatorySource.source_key == source_key)
        src = (await self._session.execute(stmt)).scalar_one_or_none()
        if src is None:
            src = RegulatorySource(
                source_key=source_key,
                authority=authority,
                jurisdiction=jurisdiction,
                official_url=official_url,
                last_content_hash=content_hash,
                last_checked_at=datetime.now(UTC),
            )
            self._session.add(src)
            await self._session.flush()
        else:
            src.last_content_hash = content_hash
            src.last_checked_at = datetime.now(UTC)

        upd = RegulatoryUpdate(
            source_id=src.id,
            authority=authority,
            title=title,
            summary=summary,
            source_url=official_url,
            content_hash=content_hash,
        )
        self._session.add(upd)
        await self._session.flush()
        return upd

    async def create_alert(
        self,
        *,
        workspace_id: uuid.UUID,
        authority: str,
        change_summary: str,
        source_url: str,
        update_id: uuid.UUID | None = None,
    ) -> RegulatoryAlert:
        """Create tenant-scoped regulatory alert."""
        alert = RegulatoryAlert(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            update_id=update_id,
            authority=authority,
            change_summary=change_summary,
            source_url=source_url,
        )
        self._session.add(alert)
        await self._session.flush()
        return alert

    async def list_alerts(self, workspace_id: uuid.UUID) -> Sequence[RegulatoryAlert]:
        """List regulatory alerts for a workspace under tenant RLS."""
        stmt = select(RegulatoryAlert).where(
            RegulatoryAlert.tenant_id == self._tenant_id,
            RegulatoryAlert.workspace_id == workspace_id,
        )
        return (await self._session.execute(stmt)).scalars().all()

    async def add_requirement_assessment_and_deadline(
        self,
        *,
        workspace_id: uuid.UUID,
        code: str,
        authority: str,
        title: str,
        category: str,
        citation_urls: list[str],
        due_date: Any,
    ) -> tuple[ComplianceRequirement, ComplianceAssessment, ComplianceDeadline]:
        """Create linked requirement, assessment, and compliance deadline."""
        req = ComplianceRequirement(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            code=code,
            authority=authority,
            title=title,
            category=category,
        )
        self._session.add(req)
        await self._session.flush()

        assessment = ComplianceAssessment(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            requirement_id=req.id,
            status="verified",
            citation_urls=citation_urls,
        )
        deadline = ComplianceDeadline(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            requirement_id=req.id,
            title=title,
            due_date=due_date,
        )
        self._session.add_all([assessment, deadline])
        await self._session.flush()
        return req, assessment, deadline


class BankingRepository:
    """Tenant-scoped banking partner assessments, HITL-gated packages, and logs."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def ensure_partner(
        self, *, partner_code: str, display_name: str, is_sandbox: bool = True
    ) -> BankingPartner:
        """Fetch or create a banking partner catalog entry."""
        stmt = select(BankingPartner).where(BankingPartner.partner_code == partner_code)
        partner = (await self._session.execute(stmt)).scalar_one_or_none()
        if partner is not None:
            return partner
        partner = BankingPartner(
            partner_code=partner_code,
            display_name=display_name,
            is_sandbox=is_sandbox,
        )
        self._session.add(partner)
        await self._session.flush()
        return partner

    async def create_package_and_log(
        self,
        *,
        workspace_id: uuid.UUID,
        partner_id: uuid.UUID,
        readiness_score: float,
        checklist: list[str],
        document_id: uuid.UUID | None = None,
    ) -> tuple[BankingReadinessAssessment, BankingPackage]:
        """Create readiness assessment and unapproved BankingPackage draft."""
        assess = BankingReadinessAssessment(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            partner_id=partner_id,
            readiness_score=readiness_score,
            missing_items=[],
        )
        pkg = BankingPackage(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            partner_id=partner_id,
            document_id=document_id,
            kyc_checklist_snapshot=checklist,
            hitl_approved=False,
            is_sandbox=True,
        )
        self._session.add_all([assess, pkg])
        await self._session.flush()
        return assess, pkg

    async def log_integration_call(
        self,
        *,
        partner_id: uuid.UUID,
        package_id: uuid.UUID | None,
        direction: str,
        endpoint: str,
        idempotency_key: str | None,
        http_status: int | None,
        request_summary: dict[str, Any],
        response_summary: dict[str, Any],
        is_sandbox: bool = True,
    ) -> BankingIntegrationLog:
        """Append scrubbed banking integration log entry."""
        entry = BankingIntegrationLog(
            tenant_id=self._tenant_id,
            partner_id=partner_id,
            package_id=package_id,
            direction=direction,
            endpoint=endpoint,
            idempotency_key=idempotency_key,
            http_status=http_status,
            request_summary_redacted=redact_sensitive_value(request_summary),
            response_summary_redacted=redact_sensitive_value(response_summary),
            is_sandbox=is_sandbox,
        )
        self._session.add(entry)
        await self._session.flush()
        return entry
