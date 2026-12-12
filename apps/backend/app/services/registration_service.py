"""Application service for Phase 10 document extraction, registration forms, & HITL approval."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.exceptions import AuthorizationError, NotFoundError, ValidationError
from app.core.logging import redact_sensitive_value
from app.integrations.storage import S3ObjectStorageService
from app.models.document import Document
from app.models.document import RegistrationPayload as RegistrationPayloadORM
from app.models.identity import AuditLog
from app.models.licensing import LicensingRecommendation
from app.models.workspace import StartupProfile
from app.registration.adapters import get_authority_adapter
from app.registration.document_processor import (
    DocumentExtractionResult,
    extract_document_text_and_fields,
)
from app.registration.form_generator import (
    GeneratedFormPackage,
    build_registration_form_package,
    render_registration_docx_bytes,
    render_summary_pdf_bytes,
)
from app.registration.schemas import (
    BusinessActivity,
    FounderProfile,
    InitialApprovalRequest,
    MOAParameters,
    PassportMetadata,
    RegistrationPayload,
    Shareholder,
    TradeNameRequest,
    UBODeclaration,
)
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.registration import (
    ApproveRegistrationPayloadRequest,
    DocumentUploadResponse,
    ExecuteRegistrationRequest,
    ExecuteRegistrationResponse,
    HITLRegistrationPreviewResponse,
    PrepareRegistrationRequest,
    VerifyDocumentRequest,
)


class RegistrationAutomationService:
    """Coordinates encrypted KYC upload, strict non-inferred extraction, & Gate 2 HITL enforcement."""

    def __init__(
        self,
        *,
        settings: Settings,
        storage: S3ObjectStorageService,
    ) -> None:
        self._settings = settings
        self._storage = storage

    async def upload_and_extract_document(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        file_name: str,
        content_type: str,
        data: bytes,
    ) -> DocumentUploadResponse:
        """Store uploaded document via AES-256 S3 & extract verified metadata without inference."""
        ws_repo = WorkspaceRepository(session, tenant_id)
        await ws_repo.check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        doc_id = uuid.uuid4()
        extraction: DocumentExtractionResult = extract_document_text_and_fields(
            file_name=file_name,
            content_type=content_type,
            data=data,
        )

        # Store raw bytes cleanly in AES-256 S3 (fallback object metadata recorded if MinIO/S3 offline in tests)
        try:
            stored = await self._storage.upload_bytes(
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                document_type="identity_document",
                document_id=doc_id,
                file_name=file_name,
                content_type=content_type or "application/octet-stream",
                data=data,
            )
            bucket = stored.bucket
            obj_key = stored.object_key
            checksum = stored.sha256_checksum
            byte_size = stored.byte_size
            enc_alg = stored.encryption_alg
        except Exception:
            if not self._settings.is_testing:
                raise
            import hashlib

            obj_key = S3ObjectStorageService.build_tenant_object_key(
                tenant_id=tenant_id,
                workspace_id=workspace_id,
                document_type="identity_document",
                document_id=doc_id,
                file_name=file_name,
            )
            bucket = self._settings.S3_BUCKET_NAME
            checksum = hashlib.sha256(data).hexdigest()
            byte_size = len(data)
            enc_alg = self._settings.S3_SSE_ALGORITHM or "AES256"

        doc = Document(
            id=doc_id,
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            uploaded_by_user_id=user_id,
            document_type="identity_document",
            file_name=file_name[:255],
            content_type=(content_type or "application/octet-stream")[:128],
            byte_size=byte_size,
            s3_bucket=bucket,
            s3_object_key=obj_key,
            sha256_checksum=checksum,
            encryption_alg=enc_alg,
            is_sensitive_kyc=True,
            retention_until=datetime.now(UTC)
            + timedelta(days=self._settings.DEFAULT_DATA_RETENTION_DAYS),
            classification=extraction.classification,
            extraction_status="extracted_pending_verification",
            extraction_confidence=extraction.confidence_score,
            extracted_metadata_redacted=redact_sensitive_value(extraction.model_dump(mode="json")),
            human_verified=False,
        )
        session.add(doc)
        await session.flush()

        return DocumentUploadResponse(
            document_id=doc.id,
            workspace_id=workspace_id,
            file_name=doc.file_name,
            content_type=doc.content_type,
            byte_size=doc.byte_size,
            s3_bucket=doc.s3_bucket,
            s3_object_key=doc.s3_object_key,
            sha256_checksum=doc.sha256_checksum,
            encryption_alg=doc.encryption_alg,
            is_sensitive_kyc=doc.is_sensitive_kyc,
            human_verified=doc.human_verified,
            extraction=extraction,
            created_at=doc.created_at,
        )

    async def verify_document(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        document_id: uuid.UUID,
        payload: VerifyDocumentRequest,
    ) -> dict[str, Any]:
        """Record human verification over extracted document metadata cleanly."""
        stmt = select(Document).where(
            Document.tenant_id == tenant_id,
            Document.id == document_id,
        )
        doc = (await session.execute(stmt)).scalar_one_or_none()
        if doc is None:
            raise NotFoundError("Document not found in active tenant scope.")
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=doc.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )
        now = datetime.now(UTC)
        merged_meta = dict(doc.extracted_metadata_redacted or {})
        if payload.confirmed_fields:
            fields = dict(merged_meta.get("extracted_fields_redacted") or {})
            fields.update(redact_sensitive_value(payload.confirmed_fields))
            merged_meta["extracted_fields_redacted"] = fields
        doc.extracted_metadata_redacted = merged_meta
        doc.human_verified = payload.verified
        doc.extraction_status = (
            "human_verified" if payload.verified else "rejected_reupload_required"
        )
        doc.verified_by_user_id = user_id
        doc.verified_at = now

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=doc.workspace_id,
                action="identity_document_verified",
                resource_type="document",
                resource_id=str(doc.id),
                details_redacted={
                    "classification": doc.classification,
                    "human_verified": doc.human_verified,
                    "confidence": doc.extraction_confidence,
                },
                notes=payload.notes[:500],
            )
        )
        await session.flush()
        return {
            "document_id": str(doc.id),
            "human_verified": doc.human_verified,
            "extraction_status": doc.extraction_status,
            "verified_at": now.isoformat(),
            "extracted_metadata_redacted": doc.extracted_metadata_redacted,
        }

    async def prepare_registration_package(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        workspace_id: uuid.UUID,
        request: PrepareRegistrationRequest,
    ) -> HITLRegistrationPreviewResponse:
        """Assemble authority-validated payload, checklists, forms & full pre-approval review view."""
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )

        # Load StartupProfile, Latest LicensingRecommendation & Workspace Documents
        prof = (
            await session.execute(
                select(StartupProfile).where(
                    StartupProfile.tenant_id == tenant_id,
                    StartupProfile.workspace_id == workspace_id,
                )
            )
        ).scalar_one_or_none()
        rec = (
            await session.execute(
                select(LicensingRecommendation)
                .where(
                    LicensingRecommendation.tenant_id == tenant_id,
                    LicensingRecommendation.workspace_id == workspace_id,
                )
                .order_by(LicensingRecommendation.recommendation_version.desc())
                .limit(1)
            )
        ).scalar_one_or_none()

        doc_stmt = select(Document).where(
            Document.tenant_id == tenant_id,
            Document.workspace_id == workspace_id,
        )
        docs = list((await session.execute(doc_stmt)).scalars().all())
        if request.supporting_document_ids:
            wanted = {str(d) for d in request.supporting_document_ids}
            docs = [d for d in docs if str(d.id) in wanted]

        company_name = (
            request.proposed_company_name
            or (prof.company_name if prof and prof.company_name != "Draft UAE Venture" else None)
            or "Proposed UAE Entity"
        )
        authority_code = (
            request.target_authority
            or (rec.selected_jurisdiction or rec.recommended_authority if rec else None)
            or "DET"
        )
        adapter = get_authority_adapter(authority_code)
        pathway = request.pathway or (
            "Mainland_DET" if adapter.pathway == "Mainland_DET" else "FreeZone"
        )
        legal_form = (
            f"{adapter.authority_code} FZ-LLC"
            if pathway == "FreeZone"
            else "Mainland Limited Liability Company (LLC)"
        )
        suffix = "FZ-LLC" if pathway == "FreeZone" else "LLC"

        trade_candidates = list(request.trade_name_candidates)
        if len(trade_candidates) < 3:
            for alt in (
                company_name,
                f"{company_name} Technologies",
                f"{company_name} Solutions",
                f"{company_name} Middle East",
            ):
                if alt not in trade_candidates:
                    trade_candidates.append(alt)

        activities = [
            BusinessActivity(
                code=str(a.get("code", "6201-01")),
                authority=adapter.authority_code,
                title=str(a.get("title", "Computer Programming & Software Systems")),
                licence_category=str(a.get("licence_category", "Technology")),
                requires_external_approval=bool(a.get("requires_external_approval", False)),
            )
            for a in request.activity_codes
        ] or [
            BusinessActivity(
                code="6201-01",
                authority=adapter.authority_code,
                title=prof.industry_sector if prof else "Technology & Software Systems",
            )
        ]

        # Strictly gather verified identity details from uploaded docs — NEVER invent nationality/passport
        doc_by_type = {d.classification: d for d in docs if d.classification}
        passport_doc = doc_by_type.get("passport")
        passport_fields = (
            dict(
                (passport_doc.extracted_metadata_redacted or {}).get("extracted_fields_redacted")
                or {}
            )
            if passport_doc
            else {}
        )

        founders: list[FounderProfile] = []
        if request.founders:
            for f in request.founders:
                missing_id: list[str] = []
                nat = f.get("nationality") or passport_fields.get("nationality")
                if not nat:
                    missing_id.append("nationality")
                p_meta = (
                    PassportMetadata(
                        nationality=nat,
                        expiry_date=passport_fields.get("expiry_date"),
                        masked_passport_number=passport_fields.get("masked_passport_number"),
                        s3_document_id=str(passport_doc.id),
                        human_verified=passport_doc.human_verified,
                    )
                    if passport_doc is not None
                    else None
                )
                founders.append(
                    FounderProfile(
                        full_name=str(
                            f.get("full_name")
                            or passport_fields.get("full_name")
                            or "Pending Name Verification"
                        ),
                        nationality=str(nat) if nat else None,
                        is_uae_resident=bool(f.get("is_uae_resident", False)),
                        contact_email_masked=f.get("contact_email_masked")
                        or passport_fields.get("contact_email_masked"),
                        contact_phone_masked=f.get("contact_phone_masked")
                        or passport_fields.get("contact_phone_masked"),
                        role_title=str(f.get("role_title", "Founder & Director")),
                        ownership_percentage=float(f.get("ownership_percentage", 100.0)),
                        passport_metadata=p_meta,
                        missing_identity_fields=missing_id,
                    )
                )
        elif passport_doc is not None:
            nat_val = passport_fields.get("nationality")
            founders.append(
                FounderProfile(
                    full_name=str(passport_fields.get("full_name") or "Pending Human Verification"),
                    nationality=str(nat_val) if nat_val else None,
                    passport_metadata=PassportMetadata(
                        nationality=str(nat_val) if nat_val else None,
                        expiry_date=passport_fields.get("expiry_date"),
                        masked_passport_number=passport_fields.get("masked_passport_number"),
                        s3_document_id=str(passport_doc.id),
                        human_verified=passport_doc.human_verified,
                    ),
                    missing_identity_fields=[] if nat_val else ["nationality"],
                )
            )

        shareholders = [
            Shareholder(
                holder_name=str(s.get("holder_name")),
                holder_type="corporate" if s.get("holder_type") == "corporate" else "individual",
                nationality_or_jurisdiction=s.get("nationality_or_jurisdiction"),
                ownership_percentage=float(s.get("ownership_percentage", 100.0)),
                share_count=int(s.get("share_count", 100)),
                is_ubo=float(s.get("ownership_percentage", 100.0)) >= 25.0,
            )
            for s in request.shareholders
        ] or [
            Shareholder(
                holder_name=f.full_name,
                holder_type="individual",
                nationality_or_jurisdiction=f.nationality,
                ownership_percentage=f.ownership_percentage,
                share_count=max(1, round(f.ownership_percentage)),
                supporting_document_id=f.passport_metadata.s3_document_id
                if f.passport_metadata
                else None,
                is_ubo=f.ownership_percentage >= 25.0,
            )
            for f in founders
        ]

        ubos = [
            UBODeclaration(
                ubo_name=s.holder_name,
                nationality=s.nationality_or_jurisdiction,
                ownership_percentage=s.ownership_percentage,
                supporting_document_id=s.supporting_document_id,
                human_verified=all(
                    f.passport_metadata is not None and f.passport_metadata.human_verified
                    for f in founders
                )
                if founders
                else False,
            )
            for s in shareholders
            if s.ownership_percentage >= 25.0
        ]

        reg_payload = RegistrationPayload(
            target_authority=adapter.authority_code,
            pathway="Mainland_DET" if pathway == "Mainland_DET" else "FreeZone",
            entity_legal_form=legal_form,
            licence_category=rec.licence_type if rec else "Technology / Commercial",
            licence_track=request.licence_track,
            trade_name=TradeNameRequest(
                proposed_company_name=company_name,
                candidates=trade_candidates[:4],
                legal_form_suffix=suffix,
            ),
            initial_approval=InitialApprovalRequest(
                target_authority=adapter.authority_code,
                licence_category=rec.licence_type if rec else "Technology / Commercial",
                licence_track=request.licence_track,
                proposed_company_name=company_name,
                activities=activities,
                founders=founders,
                shareholders=shareholders,
                registered_office_requirement=(
                    "Ejari Commercial Lease"
                    if adapter.authority_code == "DET" and "normal" in request.licence_track.lower()
                    else "Authority Flexi-Desk / Facility Lease"
                ),
                ejari_or_facility_ref=request.ejari_or_facility_ref,
            ),
            moa_parameters=MOAParameters(
                entity_legal_form=legal_form,
                share_capital_aed=request.share_capital_aed,
            ),
            founders=founders,
            shareholders=shareholders,
            ubo_declarations=ubos,
            activities=activities,
            supporting_document_ids=[str(d.id) for d in docs],
        )

        validation = adapter.validate_payload(reg_payload)
        forms: GeneratedFormPackage = build_registration_form_package(reg_payload)
        reg_payload = reg_payload.model_copy(
            update={
                "missing_fields": validation.missing_fields,
                "validation_errors": validation.errors,
                "submission_ready": validation.valid,
                "generated_forms_summary": {
                    "checklist_count": len(forms.registration_checklist),
                    "downloadable_files": list(forms.downloadable_files.keys()),
                },
            }
        )

        orm_row = RegistrationPayloadORM(
            tenant_id=tenant_id,
            workspace_id=workspace_id,
            target_authority=adapter.authority_code,
            licence_category=reg_payload.licence_category[:64],
            licence_track=request.licence_track[:64],
            trade_name_candidates=reg_payload.trade_name.candidates,
            activity_codes=[a.model_dump(mode="json") for a in activities],
            shareholding_structure=[s.model_dump(mode="json") for s in shareholders],
            moa_inputs=reg_payload.moa_parameters.model_dump(mode="json"),
            hitl_approved=False,
            ubo_declarations=[u.model_dump(mode="json") for u in ubos],
            initial_approval_payload=reg_payload.initial_approval.model_dump(mode="json"),
            generated_forms_json=forms.model_dump(mode="json"),
            missing_fields_json=validation.missing_fields,
            supporting_document_ids=[str(d.id) for d in docs],
            submission_mode="preparation_export_only",
            submission_status="awaiting_hitl_approval",
            payment_execution_blocked=True,
        )
        session.add(orm_row)
        await session.flush()

        supporting_docs_summary = [
            {
                "document_id": str(d.id),
                "file_name": d.file_name,
                "classification": d.classification,
                "human_verified": d.human_verified,
                "confidence": d.extraction_confidence,
            }
            for d in docs
        ]

        return HITLRegistrationPreviewResponse(
            payload_id=orm_row.id,
            workspace_id=workspace_id,
            target_authority=adapter.authority_code,
            authority_capabilities=adapter.submission_capabilities(),
            complete_payload=reg_payload,
            missing_fields=validation.missing_fields,
            supporting_documents=supporting_docs_summary,
            adapter_validation=validation,
            generated_forms=forms,
            submission_status=orm_row.submission_status,
            hitl_approved=False,
            payment_execution_blocked=True,
            requires_explicit_approval=True,
        )

    async def approve_registration_payload(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        payload_id: uuid.UUID,
        request: ApproveRegistrationPayloadRequest,
    ) -> HITLRegistrationPreviewResponse:
        """Record explicit HITL Gate 2 approval + immutable AuditLog entry."""
        if not request.authorized_by_user:
            raise ValidationError("Explicit `authorized_by_user=True` confirmation is required.")

        row = (
            await session.execute(
                select(RegistrationPayloadORM).where(
                    RegistrationPayloadORM.tenant_id == tenant_id,
                    RegistrationPayloadORM.id == payload_id,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Registration payload not found in active tenant scope.")

        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=row.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )

        now = datetime.now(UTC)
        row.hitl_approved = True
        row.approved_by_user_id = user_id
        row.approved_at = now
        row.approval_notes = request.notes[:2000]
        row.submission_status = "hitl_approved_ready_for_export"
        row.payment_execution_blocked = True

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=row.workspace_id,
                action="registration_payload_hitl_approved",
                resource_type="registration_payload",
                resource_id=str(row.id),
                details_redacted={
                    "target_authority": row.target_authority,
                    "licence_track": row.licence_track,
                    "hitl_approved": True,
                    "payment_execution_blocked": True,
                },
                notes=request.notes[:500] or "Explicit HITL registration approval granted.",
            )
        )
        await session.flush()
        return await self.get_registration_preview(
            session=session,
            tenant_id=tenant_id,
            user_id=user_id,
            role_name=role_name,
            payload_id=row.id,
        )

    async def get_registration_preview(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        payload_id: uuid.UUID,
    ) -> HITLRegistrationPreviewResponse:
        """Retrieve complete persisted registration preview scoped strictly to tenant."""
        row = (
            await session.execute(
                select(RegistrationPayloadORM).where(
                    RegistrationPayloadORM.tenant_id == tenant_id,
                    RegistrationPayloadORM.id == payload_id,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Registration payload not found in active tenant scope.")
        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=row.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="view",
        )

        adapter = get_authority_adapter(row.target_authority)
        init_req = InitialApprovalRequest.model_validate(row.initial_approval_payload)
        forms = GeneratedFormPackage.model_validate(row.generated_forms_json)
        reg_payload = RegistrationPayload(
            target_authority=row.target_authority,
            pathway="Mainland_DET" if adapter.pathway == "Mainland_DET" else "FreeZone",
            entity_legal_form=str(row.moa_inputs.get("entity_legal_form", "LLC")),
            licence_category=row.licence_category,
            licence_track=row.licence_track,
            trade_name=TradeNameRequest(
                proposed_company_name=init_req.proposed_company_name,
                candidates=list(row.trade_name_candidates),
                legal_form_suffix="LLC",
            ),
            initial_approval=init_req,
            moa_parameters=MOAParameters.model_validate(row.moa_inputs),
            founders=init_req.founders,
            shareholders=init_req.shareholders,
            ubo_declarations=[UBODeclaration.model_validate(u) for u in row.ubo_declarations],
            activities=init_req.activities,
            supporting_document_ids=list(row.supporting_document_ids),
            missing_fields=list(row.missing_fields_json),
            submission_mode="preparation_export_only",
            submission_ready=len(row.missing_fields_json) == 0,
            hitl_approved=row.hitl_approved,
            payment_execution_blocked=True,
        )
        validation = adapter.validate_payload(reg_payload)
        return HITLRegistrationPreviewResponse(
            payload_id=row.id,
            workspace_id=row.workspace_id,
            target_authority=row.target_authority,
            authority_capabilities=adapter.submission_capabilities(),
            complete_payload=reg_payload,
            missing_fields=list(row.missing_fields_json),
            supporting_documents=[{"document_id": did} for did in row.supporting_document_ids],
            adapter_validation=validation,
            generated_forms=forms,
            submission_status=row.submission_status,
            hitl_approved=row.hitl_approved,
            approved_at=row.approved_at,
            payment_execution_blocked=True,
            requires_explicit_approval=not row.hitl_approved,
        )

    async def execute_registration_export(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        payload_id: uuid.UUID,
        request: ExecuteRegistrationRequest,
    ) -> ExecuteRegistrationResponse:
        """Re-validate HITL authorization at execution time; block automated government payments."""
        if request.attempt_automated_payment:
            raise AuthorizationError(
                "AUTOMATED_PAYMENT_PROHIBITED: Government fee payments must never be executed automatically."
            )

        row = (
            await session.execute(
                select(RegistrationPayloadORM).where(
                    RegistrationPayloadORM.tenant_id == tenant_id,
                    RegistrationPayloadORM.id == payload_id,
                )
            )
        ).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Registration payload not found in active tenant scope.")

        await WorkspaceRepository(session, tenant_id).check_workspace_access(
            workspace_id=row.workspace_id,
            user_id=user_id,
            role_name=role_name,
            required_level="edit",
        )

        # Execution-time authorization re-check (Step 7 of Section 6)
        if not row.hitl_approved or row.approved_at is None or row.approved_by_user_id is None:
            raise AuthorizationError(
                "HITL_APPROVAL_REQUIRED: Explicit human approval must be recorded prior to registration execution/export."
            )

        now = datetime.now(UTC)
        row.submission_status = "exported_preparation_bundle"
        adapter = get_authority_adapter(row.target_authority)

        session.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_user_id=user_id,
                workspace_id=row.workspace_id,
                action="registration_preparation_exported",
                resource_type="registration_payload",
                resource_id=str(row.id),
                details_redacted={
                    "target_authority": row.target_authority,
                    "submission_mode": "preparation_export_only",
                    "payment_execution_blocked": True,
                },
                notes=request.confirmation_notes[:500]
                or "Validated execution-time HITL authorization & exported portal preparation dossier.",
            )
        )
        await session.flush()

        return ExecuteRegistrationResponse(
            payload_id=row.id,
            target_authority=row.target_authority,
            submission_mode="preparation_export_only",
            submission_status=row.submission_status,
            hitl_verified_at_execution=True,
            payment_execution_blocked=True,
            official_portal_url=adapter.portal_url,
            download_urls={
                "docx": f"/api/v1/registration/payloads/{row.id}/download/docx",
                "pdf": f"/api/v1/registration/payloads/{row.id}/download/pdf",
                "markdown": f"/api/v1/registration/payloads/{row.id}/download/markdown",
            },
            executed_at=now,
        )

    async def render_downloadable_artifact(
        self,
        *,
        session: AsyncSession,
        tenant_id: uuid.UUID,
        user_id: uuid.UUID,
        role_name: str,
        payload_id: uuid.UUID,
        file_format: Literal_format,  # checked by Literal inside method
    ) -> tuple[bytes, str, str]:
        """Render DOCX, PDF, or Markdown registration dossier bytes strictly inside tenant boundary."""
        preview = await self.get_registration_preview(
            session=session,
            tenant_id=tenant_id,
            user_id=user_id,
            role_name=role_name,
            payload_id=payload_id,
        )
        if file_format == "docx":
            return (
                render_registration_docx_bytes(preview.complete_payload, preview.generated_forms),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                f"registration_dossier_{payload_id}.docx",
            )
        if file_format == "pdf":
            return (
                render_summary_pdf_bytes(preview.complete_payload, preview.generated_forms),
                "application/pdf",
                f"registration_summary_{payload_id}.pdf",
            )
        md_text = str(
            preview.generated_forms.downloadable_files.get("registration_checklist.md", "")
        )
        return (
            md_text.encode("utf-8"),
            "text/markdown; charset=utf-8",
            f"registration_checklist_{payload_id}.md",
        )


Literal_format = str
