"""Explainable 8-dimension Corporate Banking Readiness Engine (NOT approval probability)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.banking.adapters import BankingPartnerRequirement, get_banking_adapter


class BankingReadinessInputProfile(BaseModel):
    """Structured workspace KYB/KYC evidence state assessed against partner rules."""

    partner_code: str = "wio_business"
    jurisdiction_pathway: str = "FreeZone"
    target_authority: str = "DIC"
    licence_category: str = "Technology"
    business_sector: str = "B2B SaaS"
    is_uae_resident_founder: bool = False
    founder_kyc_verified: bool = False
    incorporation_docs_ready: bool = False
    moa_and_share_register_ready: bool = False
    ubo_declaration_verified: bool = False
    proof_of_address_available: bool = False
    source_of_funds_documented: bool = False
    source_of_wealth_documented: bool = False
    business_model_clear: bool = True
    expected_monthly_volume_aed: float | None = 50_000.0
    expected_counterparties: list[str] = Field(default_factory=list)
    financial_projections_complete: bool = True
    compliance_checklist_ready: bool = True
    capital_aed: float = 100_000.0


class ReadinessDimensionScore(BaseModel):
    """Single explainable criterion contribution for corporate banking readiness."""

    dimension: str
    weight: float
    raw_score: float = Field(ge=0.0, le=100.0)
    weighted_contribution: float
    evidence: list[str] = Field(default_factory=list)
    missing_items: list[str] = Field(default_factory=list)


class BankingReadinessReport(BaseModel):
    """Complete KYB readiness assessment with explicit non-probability score disclaimer."""

    partner_code: str
    partner_display_name: str
    readiness_score: float = Field(ge=0.0, le=100.0)
    score_methodology_disclaimer: str = (
        "Internal KYB/KYC documentation completeness score calculated transparently from weighted checklist items. "
        "It does NOT represent a bank approval probability, as partner banks have not supplied a validated underwriting scoring methodology."
    )
    is_bank_approval_probability: bool = False
    dimensions: list[ReadinessDimensionScore] = Field(default_factory=list)
    requirements: list[BankingPartnerRequirement] = Field(default_factory=list)
    missing_items: list[str] = Field(default_factory=list)
    recommended_partners: list[str] = Field(default_factory=list)


_READINESS_WEIGHTS: dict[str, float] = {
    "kyc_completeness": 0.16,
    "kyb_completeness": 0.16,
    "ownership_transparency": 0.14,
    "business_model_clarity": 0.12,
    "source_of_funds_evidence": 0.14,
    "financial_plan_completeness": 0.10,
    "expected_transaction_profile": 0.09,
    "compliance_documentation": 0.09,
}


def evaluate_banking_readiness(profile: BankingReadinessInputProfile) -> BankingReadinessReport:
    """Evaluate 8 KYB readiness dimensions transparently against banking partner rules."""
    adapter = get_banking_adapter(profile.partner_code)
    high_cap_or_reg = profile.capital_aed >= 250_000.0 or any(
        k in profile.business_sector.lower() for k in ("fintech", "crypto", "commodit", "holding")
    )
    reqs = adapter.get_requirements(
        jurisdiction_pathway=profile.jurisdiction_pathway,
        licence_category=profile.licence_category,
        is_uae_resident_founder=profile.is_uae_resident_founder,
        high_capital_or_regulated=high_cap_or_reg,
    )

    dims: list[ReadinessDimensionScore] = []
    all_missing: list[str] = []

    def _add(dim: str, raw: float, ev: list[str], miss: list[str]) -> None:
        w = _READINESS_WEIGHTS[dim]
        dims.append(
            ReadinessDimensionScore(
                dimension=dim,
                weight=w,
                raw_score=round(raw, 2),
                weighted_contribution=round(raw * w, 4),
                evidence=ev,
                missing_items=miss,
            )
        )
        all_missing.extend(miss)

    # 1. KYC completeness
    kyc_miss: list[str] = []
    kyc_score = 40.0
    if profile.founder_kyc_verified:
        kyc_score += 40.0
    else:
        kyc_miss.append("Verified founder passport biometric copy")
    if profile.is_uae_resident_founder:
        kyc_score += 20.0
    else:
        kyc_miss.append(
            "UAE Emirates ID / Resident Visa or authenticated non-resident bank attestation"
        )
    _add(
        "kyc_completeness",
        kyc_score,
        [f"resident_founder={profile.is_uae_resident_founder}"],
        kyc_miss,
    )

    # 2. KYB completeness
    kyb_miss: list[str] = []
    kyb_score = 20.0
    if profile.incorporation_docs_ready:
        kyb_score += 50.0
    else:
        kyb_miss.append("Trade Licence & Certificate of Incorporation")
    if profile.proof_of_address_available:
        kyb_score += 30.0
    else:
        kyb_miss.append("Ejari lease or Free Zone workspace agreement & founder proof of address")
    _add("kyb_completeness", kyb_score, [f"pathway={profile.jurisdiction_pathway}"], kyb_miss)

    # 3. Ownership transparency
    own_miss: list[str] = []
    own_score = 20.0
    if profile.moa_and_share_register_ready:
        own_score += 40.0
    else:
        own_miss.append("Attested MOA/AOA & Shareholder Register")
    if profile.ubo_declaration_verified:
        own_score += 40.0
    else:
        own_miss.append("Verified Cabinet Res. 109/2023 UBO Declaration")
    _add("ownership_transparency", own_score, ["Evaluates cap-table & UBO clarity"], own_miss)

    # 4. Business model clarity
    bm_score = 95.0 if profile.business_model_clear else 45.0
    bm_miss = (
        [] if profile.business_model_clear else ["Clear operating model & website/product deck"]
    )
    _add("business_model_clarity", bm_score, [f"sector={profile.business_sector}"], bm_miss)

    # 5. Source-of-funds evidence
    sof_miss: list[str] = []
    sof_score = 25.0
    if profile.source_of_funds_documented:
        sof_score += 55.0
    else:
        sof_miss.append(
            "6 months stamped personal/corporate bank statements showing capital origin"
        )
    if not high_cap_or_reg or profile.source_of_wealth_documented:
        sof_score += 20.0
    else:
        sof_miss.append(
            "Source-of-Wealth documentation required for higher capital or regulated activities"
        )
    _add(
        "source_of_funds_evidence", sof_score, [f"capital_aed={profile.capital_aed:,.0f}"], sof_miss
    )

    # 6. Financial plan completeness
    fin_score = 95.0 if profile.financial_projections_complete else 35.0
    fin_miss = (
        []
        if profile.financial_projections_complete
        else ["12-month Revenue/OpEx/Cash-Flow projections"]
    )
    _add("financial_plan_completeness", fin_score, ["12-month financial model coverage"], fin_miss)

    # 7. Expected transaction profile
    tx_miss: list[str] = []
    tx_score = 30.0
    if profile.expected_monthly_volume_aed is not None and profile.expected_monthly_volume_aed > 0:
        tx_score += 35.0
    else:
        tx_miss.append("Expected monthly inbound/outbound transaction volume estimate")
    if profile.expected_counterparties:
        tx_score += 35.0
    else:
        tx_miss.append("List of expected B2B/B2C counterparties & remittance corridors")
    _add(
        "expected_transaction_profile",
        tx_score,
        [f"counterparties_count={len(profile.expected_counterparties)}"],
        tx_miss,
    )

    # 8. Compliance documentation
    comp_score = 90.0 if profile.compliance_checklist_ready else 40.0
    comp_miss = (
        []
        if profile.compliance_checklist_ready
        else ["AML/FTA tax & regulatory compliance checklist"]
    )
    _add(
        "compliance_documentation", comp_score, [f"authority={profile.target_authority}"], comp_miss
    )

    total = round(sum(d.weighted_contribution for d in dims), 2)
    partners = (
        ["emirates_nbd", "wio_business", "fab_corporate"]
        if profile.jurisdiction_pathway == "Mainland_DET"
        else ["wio_business", "mashreq_neobiz", "emirates_nbd"]
    )
    return BankingReadinessReport(
        partner_code=adapter.partner_code,
        partner_display_name=adapter.display_name,
        readiness_score=total,
        dimensions=dims,
        requirements=reqs,
        missing_items=list(dict.fromkeys(all_missing)),
        recommended_partners=partners,
    )
