"""Corporate banking readiness evaluation & HITL-gated submission guard tools."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from app.core.exceptions import AuthorizationError


def evaluate_uae_bank_partners(
    *,
    jurisdiction_pathway: str,
    authority: str,
    industry_sector: str,
    preferred_bank_tier: str,
    is_uae_resident_founder: bool,
) -> dict[str, Any]:
    """Return clearly labeled UAE corporate banking readiness guidance (no external submission)."""
    digital_banks = ["Wio Business (UAE Digital)", "Mashreq NeoBiz"]
    tier1_banks = ["Emirates NBD", "ADCB Corporate Banking", "First Abu Dhabi Bank (FAB)"]

    if preferred_bank_tier == "tier1_uae" or jurisdiction_pathway == "Mainland_DET":
        recommended = [*tier1_banks[:2], digital_banks[0]]
    else:
        recommended = [*digital_banks, tier1_banks[0]]

    checklist = [
        "Certificate of Incorporation / Commercial Trade License copy",
        "Memorandum & Articles of Association (MOA/AOA) attested by jurisdiction",
        "Shareholders Register and UBO Declaration (>=25% ownership/control)",
        "Ejari or Free Zone Lease / Flexi-Desk Agreement",
        "6 months personal or corporate bank statements evidencing initial capital source",
        "First-year client contracts, LOIs, or signed SaaS pipeline invoices (if available)",
        "Encrypted S3 reference to verified KYC passport & UAE visa/Emirates ID (when issued)",
    ]
    missing: list[str] = []
    if not is_uae_resident_founder:
        missing.append(
            "Non-resident signatory proof (Emirates ID or authenticated in-person bank verification)"
        )
    if "crypto" in industry_sector.lower() or "fintech" in industry_sector.lower():
        missing.append(
            f"Regulatory NOC / VARA or DFSA confirmation prior to {authority} KYB onboarding"
        )

    score = 84.0 if is_uae_resident_founder else 68.0
    if jurisdiction_pathway == "FreeZone" and not is_uae_resident_founder:
        score = min(score, 65.0)

    return {
        "recommended_banks": recommended,
        "kyc_kyb_checklist": checklist,
        "missing_banking_documents": missing,
        "readiness_score": score,
        "is_sample_estimate": True,
    }


@tool("prepare_banking_readiness_check")
def prepare_banking_readiness_check(
    jurisdiction_pathway: str,
    authority: str,
    industry_sector: str,
    preferred_bank_tier: str = "digital",
    is_uae_resident_founder: bool = False,
) -> dict[str, Any]:
    """Evaluate read-only UAE corporate bank KYC/KYB readiness requirements."""
    return evaluate_uae_bank_partners(
        jurisdiction_pathway=jurisdiction_pathway,
        authority=authority,
        industry_sector=industry_sector,
        preferred_bank_tier=preferred_bank_tier,
        is_uae_resident_founder=is_uae_resident_founder,
    )


def assert_hitl_approved_for_external_dispatch(*, hitl_approved: bool, action: str) -> None:
    """Fail-closed guard blocking external portal/bank submission unless HITL approved."""
    if not hitl_approved:
        raise AuthorizationError(
            f"HITL Gate 2 approval required before executing external action '{action}'."
        )
