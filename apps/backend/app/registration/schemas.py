"""Phase 10 Section 3 strict Pydantic v2 corporate registration schemas."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator


class PassportMetadata(BaseModel):
    """Strictly redacted passport metadata (NEVER stores unmasked raw passport IDs in DB)."""

    issuing_country: str | None = None
    nationality: str | None = None
    expiry_date: str | None = None
    masked_passport_number: str | None = None
    s3_document_id: str | None = None
    human_verified: bool = False


class FounderProfile(BaseModel):
    """Structured founder identity & contact record with explicit missing field tracking."""

    full_name: str = Field(..., min_length=1, max_length=200)
    nationality: str | None = None
    is_uae_resident: bool = False
    contact_email_masked: str | None = None
    contact_phone_masked: str | None = None
    role_title: str = "Founder & Director"
    ownership_percentage: float = Field(default=100.0, gt=0.0, le=100.0)
    passport_metadata: PassportMetadata | None = None
    missing_identity_fields: list[str] = Field(default_factory=list)


class Shareholder(BaseModel):
    """Shareholder cap-table entry supporting individual and corporate members."""

    holder_name: str = Field(..., min_length=1, max_length=200)
    holder_type: Literal["individual", "corporate"] = "individual"
    nationality_or_jurisdiction: str | None = None
    ownership_percentage: float = Field(..., gt=0.0, le=100.0)
    share_count: int = Field(default=100, ge=1)
    supporting_document_id: str | None = None
    is_ubo: bool = True


class UBODeclaration(BaseModel):
    """UAE Cabinet Resolution 109/2023 Ultimate Beneficial Owner declaration (>=25% ownership/control)."""

    ubo_name: str = Field(..., min_length=1, max_length=200)
    nationality: str | None = None
    ownership_percentage: float = Field(..., ge=0.0, le=100.0)
    control_basis: str = "Direct equity ownership >= 25%"
    cabinet_resolution_ref: str = "Cabinet Resolution No. 109 of 2023"
    supporting_document_id: str | None = None
    human_verified: bool = False
    declared_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class BusinessActivity(BaseModel):
    """Official UAE DET or Free Zone business activity code & approval scope."""

    code: str = Field(..., min_length=2, max_length=64)
    authority: str = Field(..., min_length=2, max_length=100)
    title: str = Field(..., min_length=2, max_length=255)
    licence_category: str = "Commercial / Technology"
    requires_external_approval: bool = False
    external_authority: str | None = None


class TradeNameRequest(BaseModel):
    """UAE authority trade name reservation candidate list & compliance checks."""

    proposed_company_name: str = Field(..., min_length=2, max_length=200)
    candidates: list[str] = Field(..., min_length=3)
    legal_form_suffix: str = "LLC"
    arabic_transliteration_required: bool = True
    restricted_words_checked: bool = True


class InitialApprovalRequest(BaseModel):
    """Authority initial approval dossier payload."""

    target_authority: str
    licence_category: str
    licence_track: str
    proposed_company_name: str
    activities: list[BusinessActivity] = Field(default_factory=list)
    founders: list[FounderProfile] = Field(default_factory=list)
    shareholders: list[Shareholder] = Field(default_factory=list)
    registered_office_requirement: str
    ejari_or_facility_ref: str | None = None


class MOAParameters(BaseModel):
    """Memorandum of Association (MoA) / Articles preparation data."""

    entity_legal_form: str
    registered_emirate: str = "Dubai, UAE"
    share_capital_aed: float = Field(default=50_000.0, ge=0.0)
    total_shares: int = Field(default=100, ge=1)
    share_par_value_aed: float = Field(default=500.0, gt=0.0)
    management_structure: str = "Sole Managing Director / General Manager"
    fiscal_year_end: str = "December 31"
    notarization_method: str = "Dubai Courts Notary / Digital Authority Portal Signing"


class RegistrationPayload(BaseModel):
    """Complete authority-validated Phase 10 corporate registration dossier."""

    target_authority: str
    pathway: Literal["Mainland_DET", "FreeZone"]
    entity_legal_form: str
    licence_category: str
    licence_track: str
    trade_name: TradeNameRequest
    initial_approval: InitialApprovalRequest
    moa_parameters: MOAParameters
    founders: list[FounderProfile] = Field(default_factory=list)
    shareholders: list[Shareholder] = Field(default_factory=list)
    ubo_declarations: list[UBODeclaration] = Field(default_factory=list)
    activities: list[BusinessActivity] = Field(default_factory=list)
    supporting_document_ids: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    validation_errors: list[str] = Field(default_factory=list)
    submission_mode: Literal["preparation_export_only"] = "preparation_export_only"
    submission_ready: bool = False
    hitl_approved: bool = False
    payment_execution_blocked: bool = True
    generated_forms_summary: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _enforce_payment_guard(self) -> RegistrationPayload:
        # Government fee payments MUST NEVER execute automatically
        self.payment_execution_blocked = True
        return self
