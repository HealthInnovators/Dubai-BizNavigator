"""Extensible UAE Corporate Banking Integration Adapters (Sandbox / Mock Only)."""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.core.config import Settings
from app.core.exceptions import AuthorizationError


class BankingPartnerRequirement(BaseModel):
    """Single KYB/KYC requirement retrieved from a corporate banking partner catalog."""

    category: Literal[
        "company_incorporation_documents",
        "trade_licence",
        "moa",
        "shareholder_information",
        "ubo_declarations",
        "founder_identity_verification",
        "proof_of_address",
        "business_activity",
        "expected_transaction_volumes",
        "source_of_funds",
        "source_of_wealth",
        "expected_counterparties",
        "financial_projections",
    ]
    requirement_code: str
    description: str
    mandatory: bool = True
    notes: str = ""


class BankingSandboxSubmissionResult(BaseModel):
    """Honest sandbox or preparation-only submission envelope."""

    partner_code: str
    partner_reference_id: str
    submission_mode: Literal["sandbox_mock_api", "preparation_export_only"]
    submission_status: str
    is_sandbox: bool = True
    production_api_used: bool = False
    transaction_execution_blocked: bool = True
    submitted_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class BankingIntegrationAdapter(ABC):
    """Abstract Banking Integration Adapter decoupling KYB readiness from live bank APIs."""

    partner_code: str
    display_name: str
    bank_tier: Literal["digital", "tier1_uae", "international"]
    supports_mtls: bool
    is_sandbox: bool = True
    approved_partner_integration: bool = True

    def capability_metadata(self) -> dict[str, Any]:
        """Declare honest integration capabilities (never assumes production bank APIs)."""
        return {
            "partner_code": self.partner_code,
            "display_name": self.display_name,
            "bank_tier": self.bank_tier,
            "supports_mtls": self.supports_mtls,
            "is_sandbox": self.is_sandbox,
            "production_bank_api_available": False,
            "approved_partner_integration": self.approved_partner_integration,
            "automated_transactions_blocked": True,
        }

    @abstractmethod
    def get_requirements(
        self,
        *,
        jurisdiction_pathway: str,
        licence_category: str,
        is_uae_resident_founder: bool,
        high_capital_or_regulated: bool = False,
    ) -> list[BankingPartnerRequirement]:
        """Return partner-specific checklist across all 13 Phase 11 KYB/KYC categories."""

    def _standard_13_requirements(
        self,
        *,
        jurisdiction_pathway: str,
        is_uae_resident_founder: bool,
        high_capital_or_regulated: bool,
    ) -> list[BankingPartnerRequirement]:
        reqs = [
            BankingPartnerRequirement(
                category="company_incorporation_documents",
                requirement_code="INC_CERT",
                description="Certificate of Incorporation & Establishment Card issued by Dubai DET or Free Zone.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="trade_licence",
                requirement_code="TRADE_LIC",
                description="Current UAE Commercial / Professional Trade Licence listing authorized activities.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="moa",
                requirement_code="MOA_AOA",
                description="Signed Memorandum & Articles of Association (MOA/AOA) showing share capital & signing powers.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="shareholder_information",
                requirement_code="SHARE_REG",
                description="Shareholder Register & Org Chart identifying all individual and corporate equity holders.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="ubo_declarations",
                requirement_code="UBO_109_2023",
                description="Signed Ultimate Beneficial Owner Declaration (>=25% equity/control) under Cabinet Res. 109/2023.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="founder_identity_verification",
                requirement_code="KYC_ID",
                description=(
                    "Verified Passport copy + Emirates ID / UAE Residence Visa"
                    if is_uae_resident_founder
                    else "Verified Passport copy + UAE entry stamp / non-resident signatory attestation"
                ),
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="proof_of_address",
                requirement_code="POA_LEASE",
                description=(
                    "Registered Ejari Commercial Tenancy Contract & Founder Utility Proof <=3 months"
                    if jurisdiction_pathway == "Mainland_DET"
                    else "Free Zone Desk/Lease Agreement & Founder Residential Proof <=3 months"
                ),
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="business_activity",
                requirement_code="BIZ_ACT",
                description="Detailed operational workflow, ISIC4/authority activity description, and website/product deck.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="expected_transaction_volumes",
                requirement_code="TX_VOL",
                description="Expected monthly/annual AED/USD inbound & outbound wire counts and average ticket size.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="source_of_funds",
                requirement_code="SOF_DOCS",
                description="6 months stamped personal or parent corporate bank statements evidencing origin of initial capital.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="source_of_wealth",
                requirement_code="SOW_DOCS",
                description="Founder net-worth / employment / dividend / equity exit evidence for initial capitalization.",
                mandatory=high_capital_or_regulated or not is_uae_resident_founder,
                notes="Mandatory when initial capital >= AED 250k, non-resident signatory, or FinTech/commodities.",
            ),
            BankingPartnerRequirement(
                category="expected_counterparties",
                requirement_code="COUNTERPARTIES",
                description="Top 3-5 expected customers, suppliers, countries of remittance, and signed LOIs/contracts if available.",
                mandatory=True,
            ),
            BankingPartnerRequirement(
                category="financial_projections",
                requirement_code="FIN_PROJ_12M",
                description="12-month Revenue, COGS, OpEx, P&L, Working Capital, and Cash-Flow model in AED.",
                mandatory=True,
            ),
        ]
        return reqs

    async def submit_sandbox_application(
        self,
        *,
        package_id: uuid.UUID,
        hitl_approved: bool,
        approved_partner_integration: bool,
        initiate_transaction: bool,
        settings: Settings,
        payload_summary_redacted: dict[str, Any],
    ) -> BankingSandboxSubmissionResult:
        """Execute fail-closed sandbox dispatch; NEVER permits production transactions or unapproved submission."""
        if initiate_transaction:
            raise AuthorizationError(
                "AUTOMATED_TRANSACTION_PROHIBITED: Automated financial transactions must never execute."
            )
        if not hitl_approved:
            raise AuthorizationError(
                "HITL_APPROVAL_REQUIRED: Explicit user authorization is required before submitting banking packages."
            )
        if not approved_partner_integration or not self.approved_partner_integration:
            raise AuthorizationError(
                "PARTNER_INTEGRATION_UNAPPROVED: Banking partner integration is not approved for submission."
            )
        _ = payload_summary_redacted
        _ = settings
        return BankingSandboxSubmissionResult(
            partner_code=self.partner_code,
            partner_reference_id=f"sbx_{self.partner_code}_{uuid.uuid4().hex[:10]}",
            submission_mode="sandbox_mock_api" if self.supports_mtls else "preparation_export_only",
            submission_status="sandbox_package_queued_for_kyb_review",
            is_sandbox=True,
            production_api_used=False,
            transaction_execution_blocked=True,
        )


class WioBusinessSandboxAdapter(BankingIntegrationAdapter):
    """Wio Business digital UAE SME corporate banking sandbox adapter."""

    partner_code = "wio_business"
    display_name = "Wio Business (UAE Digital Sandbox)"
    bank_tier = "digital"
    supports_mtls = True
    is_sandbox = True

    def get_requirements(
        self,
        *,
        jurisdiction_pathway: str,
        licence_category: str,
        is_uae_resident_founder: bool,
        high_capital_or_regulated: bool = False,
    ) -> list[BankingPartnerRequirement]:
        _ = licence_category
        return self._standard_13_requirements(
            jurisdiction_pathway=jurisdiction_pathway,
            is_uae_resident_founder=is_uae_resident_founder,
            high_capital_or_regulated=high_capital_or_regulated,
        )


class MashreqNeoBizSandboxAdapter(BankingIntegrationAdapter):
    """Mashreq NeoBiz corporate banking sandbox adapter."""

    partner_code = "mashreq_neobiz"
    display_name = "Mashreq NeoBiz (Sandbox)"
    bank_tier = "digital"
    supports_mtls = False
    is_sandbox = True

    def get_requirements(
        self,
        *,
        jurisdiction_pathway: str,
        licence_category: str,
        is_uae_resident_founder: bool,
        high_capital_or_regulated: bool = False,
    ) -> list[BankingPartnerRequirement]:
        _ = licence_category
        return self._standard_13_requirements(
            jurisdiction_pathway=jurisdiction_pathway,
            is_uae_resident_founder=is_uae_resident_founder,
            high_capital_or_regulated=high_capital_or_regulated,
        )


class EmiratesNBDSandboxAdapter(BankingIntegrationAdapter):
    """Emirates NBD Tier-1 corporate banking preparation/sandbox adapter."""

    partner_code = "emirates_nbd"
    display_name = "Emirates NBD Business Banking (Preparation / Sandbox)"
    bank_tier = "tier1_uae"
    supports_mtls = True
    is_sandbox = True

    def get_requirements(
        self,
        *,
        jurisdiction_pathway: str,
        licence_category: str,
        is_uae_resident_founder: bool,
        high_capital_or_regulated: bool = False,
    ) -> list[BankingPartnerRequirement]:
        _ = licence_category
        reqs = self._standard_13_requirements(
            jurisdiction_pathway=jurisdiction_pathway,
            is_uae_resident_founder=is_uae_resident_founder,
            high_capital_or_regulated=high_capital_or_regulated,
        )
        reqs.append(
            BankingPartnerRequirement(
                category="proof_of_address",
                requirement_code="ENBD_PHYS_OFFICE",
                description="Tier-1 physical site inspection / Ejari utility verification may apply prior to cheque book issuance.",
                mandatory=False,
            )
        )
        return reqs


class FABCorporateSandboxAdapter(BankingIntegrationAdapter):
    """First Abu Dhabi Bank (FAB) corporate banking preparation/sandbox adapter."""

    partner_code = "fab_corporate"
    display_name = "First Abu Dhabi Bank (FAB Corporate Preparation / Sandbox)"
    bank_tier = "tier1_uae"
    supports_mtls = False
    is_sandbox = True

    def get_requirements(
        self,
        *,
        jurisdiction_pathway: str,
        licence_category: str,
        is_uae_resident_founder: bool,
        high_capital_or_regulated: bool = False,
    ) -> list[BankingPartnerRequirement]:
        _ = licence_category
        return self._standard_13_requirements(
            jurisdiction_pathway=jurisdiction_pathway,
            is_uae_resident_founder=is_uae_resident_founder,
            high_capital_or_regulated=high_capital_or_regulated,
        )


BANKING_ADAPTER_REGISTRY: dict[str, BankingIntegrationAdapter] = {
    "wio_business": WioBusinessSandboxAdapter(),
    "mashreq_neobiz": MashreqNeoBizSandboxAdapter(),
    "emirates_nbd": EmiratesNBDSandboxAdapter(),
    "fab_corporate": FABCorporateSandboxAdapter(),
}


def get_banking_adapter(partner_code: str) -> BankingIntegrationAdapter:
    """Resolve corporate banking integration adapter cleanly."""
    key = (partner_code or "wio_business").lower().strip()
    return BANKING_ADAPTER_REGISTRY.get(key, BANKING_ADAPTER_REGISTRY["wio_business"])
