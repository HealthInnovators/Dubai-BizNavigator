"""API schemas for Phase 10 document upload, extraction verification & HITL registration approval."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.registration.adapters import AdapterValidationResult
from app.registration.document_processor import DocumentExtractionResult
from app.registration.form_generator import GeneratedFormPackage
from app.registration.schemas import RegistrationPayload


class DocumentUploadResponse(BaseModel):
    """Persisted KYC/supporting document response with strictly masked extraction preview."""

    document_id: uuid.UUID
    workspace_id: uuid.UUID
    file_name: str
    content_type: str
    byte_size: int
    s3_bucket: str
    s3_object_key: str
    sha256_checksum: str
    encryption_alg: str
    is_sensitive_kyc: bool
    human_verified: bool
    extraction: DocumentExtractionResult
    created_at: datetime


class VerifyDocumentRequest(BaseModel):
    """Human confirmation of extracted document fields before registration use."""

    model_config = ConfigDict(extra="forbid")

    confirmed_fields: dict[str, Any] = Field(default_factory=dict)
    verified: bool = True
    notes: str = Field(default="", max_length=1000)


class PrepareRegistrationRequest(BaseModel):
    """Prepare authority-specific registration forms and HITL preview dossier."""

    model_config = ConfigDict(extra="forbid")

    target_authority: str = Field(default="DET", max_length=64)
    pathway: Literal["Mainland_DET", "FreeZone"] | None = None
    licence_track: str = Field(default="Normal", max_length=64)
    proposed_company_name: str | None = Field(default=None, max_length=200)
    trade_name_candidates: list[str] = Field(default_factory=list)
    activity_codes: list[dict[str, Any]] = Field(default_factory=list)
    founders: list[dict[str, Any]] = Field(default_factory=list)
    shareholders: list[dict[str, Any]] = Field(default_factory=list)
    ejari_or_facility_ref: str | None = None
    share_capital_aed: float = Field(default=50_000.0, ge=0.0)
    supporting_document_ids: list[uuid.UUID] = Field(default_factory=list)


class HITLRegistrationPreviewResponse(BaseModel):
    """Complete pre-submission review view exposing payload, missing fields, docs, & authority."""

    payload_id: uuid.UUID
    workspace_id: uuid.UUID
    target_authority: str
    authority_capabilities: dict[str, Any]
    complete_payload: RegistrationPayload
    missing_fields: list[str]
    supporting_documents: list[dict[str, Any]]
    adapter_validation: AdapterValidationResult
    generated_forms: GeneratedFormPackage
    submission_status: str
    hitl_approved: bool
    approved_at: datetime | None = None
    payment_execution_blocked: bool = True
    requires_explicit_approval: bool = True


class ApproveRegistrationPayloadRequest(BaseModel):
    """Explicit Gate 2 human authorization to finalize/export a prepared registration dossier."""

    model_config = ConfigDict(extra="forbid")

    authorized_by_user: bool
    notes: str = Field(default="", max_length=2000)


class ExecuteRegistrationRequest(BaseModel):
    """Execute preparation/export handoff after re-validating HITL approval & payment lock."""

    model_config = ConfigDict(extra="forbid")

    attempt_automated_payment: bool = False
    confirmation_notes: str = Field(default="", max_length=1000)


class ExecuteRegistrationResponse(BaseModel):
    """Honest preparation/export result guaranteeing no unverified auto-submission or fee payment."""

    payload_id: uuid.UUID
    target_authority: str
    submission_mode: str
    submission_status: str
    hitl_verified_at_execution: bool
    payment_execution_blocked: bool
    official_portal_url: str
    download_urls: dict[str, str]
    executed_at: datetime
