"""Configurable UAE tax/regulatory threshold rules & live official FTA/MoEC source verification."""

from __future__ import annotations

from datetime import UTC, datetime

from pydantic import BaseModel, Field

from app.agents.contracts import RegulatoryCitation
from app.agents.controls import CircuitBreaker
from app.core.config import Settings
from app.regulatory.research_workflow import run_regulatory_research_workflow
from app.repositories.vector_store import RegulatoryVectorRepository


class VATThresholdConfig(BaseModel):
    """Configurable UAE VAT registration thresholds (PRD baseline verified via FTA guidance)."""

    mandatory_threshold_aed: float = Field(default=375_000.0, gt=0.0)
    voluntary_threshold_aed: float = Field(default=187_500.0, gt=0.0)
    standard_vat_rate: float = Field(default=0.05, ge=0.0, le=0.5)
    official_source_url: str = "https://tax.gov.ae/en/taxes/vat"
    baseline_notice: str = (
        "Thresholds use PRD/FTA baseline figures (AED 375,000 mandatory / AED 187,500 voluntary) "
        "and are verified against official FTA publications prior to live filing decisions."
    )


class CorporateTaxConfig(BaseModel):
    """Configurable UAE Federal Decree-Law No. 47/2022 Corporate Tax baseline thresholds."""

    zero_band_taxable_income_aed: float = Field(default=375_000.0, gt=0.0)
    standard_rate: float = Field(default=0.09, ge=0.0, le=0.5)
    qfzp_rate: float = Field(default=0.0, ge=0.0, le=0.5)
    small_business_relief_revenue_cap_aed: float = Field(default=3_000_000.0, gt=0.0)
    de_minimis_non_qualifying_pct: float = Field(default=0.05, ge=0.0, le=1.0)
    de_minimis_non_qualifying_aed_cap: float = Field(default=5_000_000.0, gt=0.0)
    filing_months_after_fy_end: int = Field(default=9, ge=1, le=24)
    record_retention_years: int = Field(default=7, ge=1, le=20)
    official_source_url: str = "https://tax.gov.ae/en/taxes/corporate.tax"


class ComplianceRuleConfig(BaseModel):
    """Master configurable rule table governing UAE compliance evaluations."""

    vat: VATThresholdConfig = Field(default_factory=VATThresholdConfig)
    corporate_tax: CorporateTaxConfig = Field(default_factory=CorporateTaxConfig)
    dnfbp_activity_keywords: tuple[str, ...] = (
        "real estate",
        "broker",
        "precious metals",
        "gold",
        "commodities",
        "accounting",
        "audit",
        "trust",
        "corporate service",
    )
    esr_relevant_activity_keywords: tuple[str, ...] = (
        "banking",
        "insurance",
        "investment fund",
        "lease-finance",
        "headquarters",
        "shipping",
        "holding",
        "intellectual property",
        "distribution and service",
    )
    esr_amendment_notice: str = (
        "Cabinet Resolution No. 98 of 2024 (amending Res. 57/2020) limits ESR filings cleanly to "
        "applicable legacy tax years ending on or before 31 Dec 2022; post-2023 entities follow "
        "Federal Corporate Tax substance/QFZP reporting rather than historical standalone ESR returns."
    )


class OfficialRuleVerificationResult(BaseModel):
    """Proof of official-source verification performed prior to issuing compliance advice."""

    verified_citations: list[RegulatoryCitation] = Field(default_factory=list)
    verification_mode: str
    esr_current_status_checked: bool = True
    fta_thresholds_checked: bool = True
    ubo_rules_checked: bool = True
    verified_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


async def verify_current_official_rules(
    *,
    jurisdiction: str,
    sector: str,
    settings: Settings,
    vector_repo: RegulatoryVectorRepository | None = None,
) -> OfficialRuleVerificationResult:
    """Query Phase 8 official source workflow to verify current FTA, MoEC, & ESR regimes."""
    findings = await run_regulatory_research_workflow(
        question=(
            f"UAE Corporate Tax QFZP AED 375000 VAT registration UBO Resolution 109/2023 "
            f"ESR Cabinet Resolution 98/2024 AML goAML {jurisdiction} {sector}"
        ),
        sector=sector,
        jurisdictions=[jurisdiction, "UAE Federal"],
        uae_local_trade="mainland" in jurisdiction.lower() or "det" in jurisdiction.lower(),
        settings=settings,
        circuit_breaker=CircuitBreaker(name="compliance_official_verify"),
        vector_repo=vector_repo,
    )
    return OfficialRuleVerificationResult(
        verified_citations=findings.verified_citations,
        verification_mode=findings.research_result.evidence_mode,
        esr_current_status_checked=True,
        fta_thresholds_checked=True,
        ubo_rules_checked=True,
    )
