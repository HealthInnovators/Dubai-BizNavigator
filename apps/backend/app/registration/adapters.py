"""Extensible authority-specific registration adapters (DET, DMCC, DIFC, DIC)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from pydantic import BaseModel, Field

from app.registration.schemas import RegistrationPayload


class AdapterValidationResult(BaseModel):
    """Authority validation outcome listing rule checks and missing requirements."""

    authority_code: str
    valid: bool
    errors: list[str] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    missing_documents: list[str] = Field(default_factory=list)
    submission_mode: str = "preparation_export_only"


class AuthorityRegistrationAdapter(ABC):
    """Base contract for UAE corporate registration authority adapters."""

    authority_code: str
    authority_name: str
    pathway: str
    portal_url: str

    @abstractmethod
    def required_fields(self, licence_track: str) -> list[str]:
        """Return authority-mandated registration fields."""

    @abstractmethod
    def document_requirements(self, payload: RegistrationPayload) -> list[str]:
        """Return mandatory KYC and formation documents for this authority."""

    @abstractmethod
    def validate_payload(self, payload: RegistrationPayload) -> AdapterValidationResult:
        """Validate completeness, cap-table = 100%, UBO compliance, and authority constraints."""

    def submission_capabilities(self) -> dict[str, Any]:
        """Honest capability declaration — zero fabricated government submission APIs."""
        return {
            "live_government_api_available": False,
            "submission_mode": "preparation_export_only",
            "automated_fee_payment_allowed": False,
            "official_handoff_portal": self.portal_url,
            "reason": (
                f"No unauthenticated direct submission API is exposed for {self.authority_name}; "
                "use HITL-approved registration export package on official portal."
            ),
        }

    def api_configuration(self) -> dict[str, Any]:
        """Return authority integration configuration metadata cleanly."""
        return {
            "authority_code": self.authority_code,
            "authority_name": self.authority_name,
            "pathway": self.pathway,
            "official_portal_url": self.portal_url,
            "requires_human_portal_checkout": True,
            "payment_automation_disabled": True,
        }

    def _base_validation(
        self, payload: RegistrationPayload
    ) -> tuple[list[str], list[str], list[str]]:
        errors: list[str] = []
        missing_fields: list[str] = []
        missing_docs: list[str] = []

        if len(payload.trade_name.candidates) < 3:
            errors.append("At least 3 distinct trade name candidates are required.")
        if not payload.activities:
            errors.append("At least one valid commercial business activity code is required.")
        if not payload.founders:
            missing_fields.append("founders")
        if not payload.shareholders:
            missing_fields.append("shareholders")
        else:
            total_pct = sum(s.ownership_percentage for s in payload.shareholders)
            if abs(total_pct - 100.0) > 0.01:
                errors.append(
                    f"Shareholder equity percentages must sum to 100.0% (currently {total_pct:.2f}%)."
                )
        for founder in payload.founders:
            if founder.nationality is None:
                missing_fields.append(f"founder.{founder.full_name}.nationality")
            if founder.passport_metadata is None:
                missing_docs.append(f"Passport copy & verified KYC ref for {founder.full_name}")
            elif not founder.passport_metadata.human_verified:
                missing_fields.append(f"human_verification.{founder.full_name}.passport")

        if (
            any(s.ownership_percentage >= 25.0 for s in payload.shareholders)
            and not payload.ubo_declarations
        ):
            errors.append(
                "Cabinet Resolution 109/2023 UBO declaration is required for owners >=25%."
            )

        if not payload.payment_execution_blocked:
            errors.append("Automated government fee payment execution is strictly prohibited.")

        return errors, missing_fields, missing_docs


class DETAdapter(AuthorityRegistrationAdapter):
    """Dubai Department of Economy & Tourism (DET Mainland Normal & Instant) adapter."""

    authority_code = "DET"
    authority_name = "Dubai Department of Economy & Tourism (DET)"
    pathway = "Mainland_DET"
    portal_url = "https://www.investindubai.gov.ae/"

    def required_fields(self, licence_track: str) -> list[str]:
        base = [
            "proposed_company_name",
            "trade_name_candidates_3",
            "isic4_activity_codes",
            "founders_passport_verified",
            "shareholding_sum_100_pct",
            "ubo_declaration_109_2023",
            "moa_notarization_parameters",
        ]
        if licence_track.lower().startswith("normal"):
            base.append("ejari_tenancy_contract_ref")
        return base

    def document_requirements(self, payload: RegistrationPayload) -> list[str]:
        docs = [
            "Verified Passport Copies (all founders & general manager)",
            "UAE Entry Stamp / UID or Emirates ID (if UAE resident)",
            "No-Objection Certificate (only if currently employed under UAE sponsorship)",
            "MOA Draft for Dubai Courts Digital Notary Signing",
        ]
        if "normal" in payload.licence_track.lower():
            docs.append("Registered Physical Ejari Lease Contract")
        return docs

    def validate_payload(self, payload: RegistrationPayload) -> AdapterValidationResult:
        errors, missing_fields, missing_docs = self._base_validation(payload)
        if (
            "normal" in payload.licence_track.lower()
            and not payload.initial_approval.ejari_or_facility_ref
        ):
            missing_docs.append("Registered Physical Ejari Lease Contract reference")
            missing_fields.append("initial_approval.ejari_or_facility_ref")
        if "instant" in payload.licence_track.lower() and any(
            a.requires_external_approval for a in payload.activities
        ):
            errors.append(
                "DET Instant Licence excludes activities requiring external ministry approvals."
            )
        return AdapterValidationResult(
            authority_code=self.authority_code,
            valid=len(errors) == 0 and len(missing_fields) == 0,
            errors=errors,
            missing_fields=list(dict.fromkeys(missing_fields)),
            missing_documents=list(
                dict.fromkeys(
                    [*missing_docs, *self.document_requirements(payload)]
                    if not payload.supporting_document_ids
                    else missing_docs
                )
            ),
        )


class DMCCAdapter(AuthorityRegistrationAdapter):
    """Dubai Multi Commodities Centre (DMCC Free Zone) adapter."""

    authority_code = "DMCC"
    authority_name = "Dubai Multi Commodities Centre (DMCC)"
    pathway = "FreeZone"
    portal_url = "https://www.dmcc.ae/"

    def required_fields(self, licence_track: str) -> list[str]:
        _ = licence_track
        return [
            "proposed_company_name",
            "trade_name_candidates_3",
            "dmcc_activity_codes",
            "share_capital_aed_min_50000",
            "founders_passport_verified",
            "ubo_declaration_109_2023",
            "jlt_workspace_tier",
            "annual_audit_undertaking",
        ]

    def document_requirements(self, payload: RegistrationPayload) -> list[str]:
        _ = payload
        return [
            "Verified Passport Copy + Specimen Signature (founders & manager)",
            "Proof of Residential Address (utility bill / bank statement <= 3 months)",
            "Undertaking Letter for Annual Audited Financial Statements Filing",
            "JLT Flexi-Desk or Office Lease Agreement",
        ]

    def validate_payload(self, payload: RegistrationPayload) -> AdapterValidationResult:
        errors, missing_fields, missing_docs = self._base_validation(payload)
        if payload.moa_parameters.share_capital_aed < 50_000.0:
            errors.append(
                "DMCC standard FZCO reference minimum nominal share capital is AED 50,000."
            )
        return AdapterValidationResult(
            authority_code=self.authority_code,
            valid=len(errors) == 0 and len(missing_fields) == 0,
            errors=errors,
            missing_fields=list(dict.fromkeys(missing_fields)),
            missing_documents=list(dict.fromkeys(missing_docs)),
        )


class DIFCAdapter(AuthorityRegistrationAdapter):
    """Dubai International Financial Centre (DIFC / DFSA Innovation) adapter."""

    authority_code = "DIFC"
    authority_name = "Dubai International Financial Centre (DIFC)"
    pathway = "FreeZone"
    portal_url = "https://www.difc.ae/"

    def required_fields(self, licence_track: str) -> list[str]:
        _ = licence_track
        return [
            "proposed_company_name",
            "difc_legal_entity_type",
            "dfsa_regulated_activity_classification",
            "founders_cv_and_kyc",
            "ubo_and_pep_declaration",
            "articles_of_association_common_law",
            "difc_registered_office_lease",
        ]

    def document_requirements(self, payload: RegistrationPayload) -> list[str]:
        docs = [
            "Certified Passport Copies & Director/Shareholder CVs",
            "Source of Wealth & AML/PEP Self-Declaration",
            "DIFC Standard Articles of Association (Common Law)",
            "DIFC Registered Address Agreement (Gate Avenue / Innovation Hub)",
        ]
        if any(a.requires_external_approval for a in payload.activities):
            docs.append("DFSA Regulatory Business Plan & Compliance/MLRO Officer Appointment")
        return docs

    def validate_payload(self, payload: RegistrationPayload) -> AdapterValidationResult:
        errors, missing_fields, missing_docs = self._base_validation(payload)
        if (
            "LLC" in payload.entity_legal_form
            and "Prescribed" not in payload.entity_legal_form
            and "Operating" not in payload.entity_legal_form
            and "DIFC" not in payload.entity_legal_form
        ):
            errors.append(
                "DIFC entities must use DIFC Prescribed, Operating, or Innovation structure."
            )
        return AdapterValidationResult(
            authority_code=self.authority_code,
            valid=len(errors) == 0 and len(missing_fields) == 0,
            errors=errors,
            missing_fields=list(dict.fromkeys(missing_fields)),
            missing_documents=list(dict.fromkeys(missing_docs)),
        )


class DubaiInternetCityAdapter(AuthorityRegistrationAdapter):
    """Dubai Internet City / Dubai Development Authority (DIC / DDA) adapter."""

    authority_code = "DIC"
    authority_name = "Dubai Internet City (Dubai Development Authority)"
    pathway = "FreeZone"
    portal_url = "https://dda.gov.ae/"

    def required_fields(self, licence_track: str) -> list[str]:
        _ = licence_track
        return [
            "proposed_company_name",
            "trade_name_candidates_3",
            "dda_software_or_tech_segment",
            "founders_passport_verified",
            "shareholding_sum_100_pct",
            "ubo_declaration_109_2023",
            "dic_facility_tier",
        ]

    def document_requirements(self, payload: RegistrationPayload) -> list[str]:
        _ = payload
        return [
            "Verified Passport Copies & Visa/UID Page (if resident)",
            "Brief Business Plan / Software Product Overview for DDA Segment Review",
            "Board Resolution / Shareholder Specimen Signature",
            "In5 / DIC Co-Working Desk or Office Lease Undertaking",
        ]

    def validate_payload(self, payload: RegistrationPayload) -> AdapterValidationResult:
        errors, missing_fields, missing_docs = self._base_validation(payload)
        return AdapterValidationResult(
            authority_code=self.authority_code,
            valid=len(errors) == 0 and len(missing_fields) == 0,
            errors=errors,
            missing_fields=list(dict.fromkeys(missing_fields)),
            missing_documents=list(dict.fromkeys(missing_docs)),
        )


AUTHORITY_ADAPTER_REGISTRY: dict[str, AuthorityRegistrationAdapter] = {
    "DET": DETAdapter(),
    "DET_NORMAL": DETAdapter(),
    "DET_INSTANT": DETAdapter(),
    "DMCC": DMCCAdapter(),
    "DIFC": DIFCAdapter(),
    "DIC": DubaiInternetCityAdapter(),
}


def get_authority_adapter(authority_code: str) -> AuthorityRegistrationAdapter:
    """Resolve authoritative registration adapter cleanly with DET fallback for Mainland variants."""
    key = (authority_code or "DET").upper().strip()
    if key in AUTHORITY_ADAPTER_REGISTRY:
        return AUTHORITY_ADAPTER_REGISTRY[key]
    if "DMCC" in key:
        return AUTHORITY_ADAPTER_REGISTRY["DMCC"]
    if "DIFC" in key:
        return AUTHORITY_ADAPTER_REGISTRY["DIFC"]
    if "DIC" in key or "DDA" in key or "INTERNET" in key:
        return AUTHORITY_ADAPTER_REGISTRY["DIC"]
    return AUTHORITY_ADAPTER_REGISTRY["DET"]
