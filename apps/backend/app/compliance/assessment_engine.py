"""6-Domain UAE Tax & Regulatory Compliance Evaluation Engine."""

from __future__ import annotations

from datetime import UTC, date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.agents.contracts import RegulatoryCitation
from app.compliance.rules import ComplianceRuleConfig, OfficialRuleVerificationResult


class ComplianceAssessmentProfile(BaseModel):
    """Structured workspace profile inputs evaluated across all 6 UAE compliance domains."""

    legal_structure: str = "FreeZone FZ-LLC"
    jurisdiction: str = "DIC"
    business_activities: list[str] = Field(default_factory=lambda: ["B2B Software / SaaS"])
    expected_annual_revenue_aed: float = Field(default=600_000.0, ge=0.0)
    estimated_taxable_income_aed: float = Field(default=250_000.0, ge=0.0)
    has_25pct_plus_ubos: bool = True
    cross_border_related_parties: bool = False
    physical_uae_premises: bool = False
    has_qualifying_freezone_substance: bool = False
    has_audited_financial_statements: bool = False
    non_qualifying_income_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    non_qualifying_revenue_aed: float = Field(default=0.0, ge=0.0)
    employee_count: int = Field(default=2, ge=0, le=10_000)
    applicable_exemptions: list[str] = Field(default_factory=list)
    financial_year_end: date = Field(default_factory=lambda: date(2026, 12, 31))
    incorporation_date: date = Field(default_factory=lambda: date.today())


class VATAssessment(BaseModel):
    """Detailed UAE VAT threshold assessment backed by verified FTA baseline rules."""

    status: Literal[
        "MANDATORY_REGISTRATION",
        "VOLUNTARY_ELIGIBLE",
        "BELOW_THRESHOLD_MONITOR",
    ]
    applicable_rate: float = 0.05
    mandatory_threshold_aed: float
    voluntary_threshold_aed: float
    evaluated_revenue_aed: float
    verification_status: str
    explanation: str
    official_source_url: str


class CorporateTaxAssessment(BaseModel):
    """Detailed UAE Corporate Tax assessment (NEVER assumes Free Zone == 0% automatically)."""

    tax_registration_required: bool = True
    estimated_taxable_income_aed: float
    applicable_tax_rate: float
    qfzp_eligible: bool
    qfzp_failed_conditions: list[str] = Field(default_factory=list)
    small_business_relief_eligible: bool
    filing_deadline: date
    filing_obligations: list[str] = Field(default_factory=list)
    recordkeeping_obligations: list[str] = Field(default_factory=list)
    payment_obligations: list[str] = Field(default_factory=list)
    exemptions_applied: list[str] = Field(default_factory=list)
    explanation: str
    official_source_url: str


class DomainObligationFinding(BaseModel):
    """Uniform obligation assessment for UBO, AML/KYC, ESR, and post-incorporation licensing."""

    domain: Literal["ubo", "aml_kyc", "esr", "licensing_and_post_incorporation"]
    status: Literal[
        "mandatory", "conditional_assessment", "historical_scope_not_triggered", "recommended"
    ]
    title: str
    authority: str
    applicable: bool
    requirements: list[str] = Field(default_factory=list)
    official_source_url: str
    notes: str = ""


class ComplianceDomainReport(BaseModel):
    """Complete 6-domain Phase 12 compliance assessment backed by verified official sources."""

    evaluated_profile: ComplianceAssessmentProfile
    corporate_tax: CorporateTaxAssessment
    vat: VATAssessment
    ubo: DomainObligationFinding
    aml_kyc: DomainObligationFinding
    esr: DomainObligationFinding
    licensing_and_post_incorporation: DomainObligationFinding
    official_verification: OfficialRuleVerificationResult | None = None
    citations: list[RegulatoryCitation] = Field(default_factory=list)
    assessed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


def _add_months(d: date, months: int) -> date:
    month_zero = d.month - 1 + months
    year = d.year + month_zero // 12
    month = (month_zero % 12) + 1
    day = min(d.day, 28)
    return date(year, month, day)


def evaluate_compliance_obligations(
    profile: ComplianceAssessmentProfile,
    *,
    rules: ComplianceRuleConfig | None = None,
    official_verification: OfficialRuleVerificationResult | None = None,
) -> ComplianceDomainReport:
    """Evaluate all 6 UAE compliance domains strictly without blind Free Zone / historical assumptions."""
    cfg = rules or ComplianceRuleConfig()
    jur_low = profile.jurisdiction.lower()
    struct_low = profile.legal_structure.lower()
    acts_low = " ".join(profile.business_activities).lower()
    is_free_zone = any(
        k in f"{jur_low} {struct_low}"
        for k in ("free", "fz", "dic", "dmcc", "difc", "ifza", "adgm", "commercity")
    )

    # 1. VAT Assessment (configurable thresholds verified against FTA baseline)
    rev = profile.expected_annual_revenue_aed
    if rev >= cfg.vat.mandatory_threshold_aed:
        vat_status: Literal[
            "MANDATORY_REGISTRATION",
            "VOLUNTARY_ELIGIBLE",
            "BELOW_THRESHOLD_MONITOR",
        ] = "MANDATORY_REGISTRATION"
        vat_expl = (
            f"Expected taxable supplies AED {rev:,.0f} >= mandatory threshold AED "
            f"{cfg.vat.mandatory_threshold_aed:,.0f}; must register on FTA EmaraTax within 30 days of crossing threshold."
        )
    elif rev >= cfg.vat.voluntary_threshold_aed:
        vat_status = "VOLUNTARY_ELIGIBLE"
        vat_expl = (
            f"Expected taxable supplies AED {rev:,.0f} sits between AED {cfg.vat.voluntary_threshold_aed:,.0f} "
            f"and AED {cfg.vat.mandatory_threshold_aed:,.0f}; eligible for voluntary VAT registration."
        )
    else:
        vat_status = "BELOW_THRESHOLD_MONITOR"
        vat_expl = (
            f"Expected taxable supplies AED {rev:,.0f} < AED {cfg.vat.voluntary_threshold_aed:,.0f}; "
            "monitor rolling 12-month taxable supplies monthly for crossing."
        )

    vat_res = VATAssessment(
        status=vat_status,
        applicable_rate=cfg.vat.standard_vat_rate,
        mandatory_threshold_aed=cfg.vat.mandatory_threshold_aed,
        voluntary_threshold_aed=cfg.vat.voluntary_threshold_aed,
        evaluated_revenue_aed=rev,
        verification_status=(
            official_verification.verification_mode
            if official_verification
            else "fta_baseline_config_requires_live_check"
        ),
        explanation=vat_expl,
        official_source_url=cfg.vat.official_source_url,
    )

    # 2. Corporate Tax Assessment (NEVER blindly assume Free Zone == 0%)
    ct_cfg = cfg.corporate_tax
    qfzp_failed: list[str] = []
    if not is_free_zone:
        qfzp_failed.append("Entity is not incorporated in a Qualifying Free Zone.")
    else:
        if not profile.has_qualifying_freezone_substance:
            qfzp_failed.append(
                "Adequate UAE Free Zone core income-generating substance (employees, assets, opex) unverified."
            )
        if not profile.has_audited_financial_statements:
            qfzp_failed.append(
                "Preparing and maintaining audited financial statements is mandatory for QFZP status."
            )
        if (
            profile.non_qualifying_income_pct > (ct_cfg.de_minimis_non_qualifying_pct * 100.0)
            or profile.non_qualifying_revenue_aed > ct_cfg.de_minimis_non_qualifying_aed_cap
        ):
            qfzp_failed.append(
                "Non-qualifying revenue exceeds Article 18 / Ministerial Decision de-minimis limits (<=5% or AED 5M)."
            )
        if profile.employee_count == 0 or not profile.physical_uae_premises:
            qfzp_failed.append(
                "Physical UAE Free Zone office presence and dedicated staffing are required for QFZP."
            )

    qfzp_eligible = (
        is_free_zone
        and len(qfzp_failed) == 0
        and ("non_qfzp_election" not in profile.applicable_exemptions)
    )
    sbr_eligible = (
        not qfzp_eligible
        and rev <= ct_cfg.small_business_relief_revenue_cap_aed
        and ("small_business_relief" in profile.applicable_exemptions or rev <= 375_000.0)
    )

    exemptions_used = [e for e in profile.applicable_exemptions if e]
    if qfzp_eligible:
        applied_rate = ct_cfg.qfzp_rate
        ct_expl = (
            "Free Zone entity satisfies verified QFZP substance, audit, and de-minimis criteria -> "
            "0% Corporate Tax applies strictly to Qualifying Income (9% still applies to any non-qualifying taxable income above de-minimis / non-QFZP election)."
        )
    elif sbr_eligible:
        applied_rate = 0.0
        exemptions_used.append(
            "Small Business Relief (<= AED 3,000,000 revenue election where eligible)"
        )
        ct_expl = (
            "Eligible for Small Business Relief election (or taxable income <= AED 375,000 0% band); "
            "CT registration and tax return filing remain mandatory."
        )
    elif profile.estimated_taxable_income_aed <= ct_cfg.zero_band_taxable_income_aed:
        applied_rate = 0.0
        ct_expl = (
            f"Estimated taxable income AED {profile.estimated_taxable_income_aed:,.0f} is within the 0% band "
            f"(<= AED {ct_cfg.zero_band_taxable_income_aed:,.0f}); Free Zone QFZP requirements not met, so 9% will apply once taxable profit exceeds AED 375,000."
        )
    else:
        applied_rate = ct_cfg.standard_rate
        ct_expl = (
            f"Standard 9% UAE Corporate Tax applies on taxable profit exceeding AED "
            f"{ct_cfg.zero_band_taxable_income_aed:,.0f}"
            + (
                f" (Free Zone QFZP 0% NOT applicable because: {'; '.join(qfzp_failed)})."
                if is_free_zone
                else "."
            )
        )

    ct_deadline = _add_months(profile.financial_year_end, ct_cfg.filing_months_after_fy_end)
    ct_res = CorporateTaxAssessment(
        tax_registration_required=True,
        estimated_taxable_income_aed=profile.estimated_taxable_income_aed,
        applicable_tax_rate=applied_rate,
        qfzp_eligible=qfzp_eligible,
        qfzp_failed_conditions=qfzp_failed,
        small_business_relief_eligible=sbr_eligible,
        filing_deadline=ct_deadline,
        filing_obligations=[
            "Mandatory FTA EmaraTax Corporate Tax Registration within authority-prescribed window",
            f"Annual Corporate Tax Return due within {ct_cfg.filing_months_after_fy_end} months after financial year-end ({ct_deadline.isoformat()})",
        ],
        recordkeeping_obligations=[
            f"Maintain accounting books, invoices, and transfer pricing/substance records for at least {ct_cfg.record_retention_years} years",
            "Maintain audited financial statements if revenue > AED 50M or electing QFZP status",
        ],
        payment_obligations=[
            f"Settle Corporate Tax payable (if any) on or before {ct_deadline.isoformat()} directly via FTA EmaraTax"
        ],
        exemptions_applied=list(dict.fromkeys(exemptions_used)),
        explanation=ct_expl,
        official_source_url=ct_cfg.official_source_url,
    )

    # 3. UBO Domain
    ubo_res = DomainObligationFinding(
        domain="ubo",
        status="mandatory",
        title="Cabinet Resolution No. 109 of 2023 — Ultimate Beneficial Owner Register",
        authority="UAE Ministry of Economy / Registrar",
        applicable=True,
        requirements=[
            "Identify and maintain Real Beneficiary Register (individuals owning/controlling >=25%)",
            "Maintain Partners/Shareholders Register & Nominee Director Register (where applicable)",
            "Submit UBO declaration within 60 days of licensing and report changes within 15 days",
        ],
        official_source_url="https://www.moec.gov.ae/en/ultimate-beneficial-owner",
        notes=f"Declared UBOs >=25% present: {profile.has_25pct_plus_ubos}. Exempt government/listed rules only where statutory criteria apply.",
    )

    # 4. AML / KYC Domain
    is_dnfbp = any(k in acts_low for k in cfg.dnfbp_activity_keywords)
    is_fin_reg = any(
        k in f"{acts_low} {jur_low}" for k in ("fintech", "crypto", "vara", "dfsa", "payment")
    )
    aml_reqs = [
        "Customer & Counterparty KYC / Sanctions Screening per Federal Decree-Law No. 20/2018",
        "Report suspicious transactions cleanly via UAE FIU if triggered",
    ]
    if is_dnfbp:
        aml_reqs.insert(
            0,
            "Mandatory goAML registration with UAE Financial Intelligence Unit (DNFBP scope) & Compliance Officer appointment",
        )
    if is_fin_reg:
        aml_reqs.insert(0, "Sectoral AML/CTF program & MLRO sign-off (DFSA / VARA / CBUAE)")

    aml_res = DomainObligationFinding(
        domain="aml_kyc",
        status="mandatory" if (is_dnfbp or is_fin_reg) else "conditional_assessment",
        title="UAE AML/CTF & KYC Obligations (Federal Decree-Law 20/2018)",
        authority="Ministry of Economy / UAE FIU (goAML)",
        applicable=True,
        requirements=aml_reqs,
        official_source_url="https://www.moec.gov.ae/",
        notes="DNFBP / regulated financial activities carry mandatory goAML registration and independent MLRO duties.",
    )

    # 5. Economic Substance Regulations (ESR) — NEVER blindly apply historical pre-CT rules
    esr_relevant = any(k in acts_low for k in cfg.esr_relevant_activity_keywords)
    post_2022 = profile.incorporation_date > date(2022, 12, 31)
    esr_reqs: list[str] = []
    if esr_relevant and not post_2022:
        esr_status: Literal[
            "mandatory", "conditional_assessment", "historical_scope_not_triggered", "recommended"
        ] = "mandatory"
        esr_reqs.append(
            "Review legacy ESR Notifications/Reports ONLY for FYs ending on or before 31 Dec 2022 under Cabinet Res. 98/2024."
        )
    elif is_free_zone and profile.has_qualifying_freezone_substance:
        esr_status = "conditional_assessment"
        esr_reqs.append(
            "Verify substance requirements directly under UAE Corporate Tax QFZP framework rather than standalone ESR filing for post-2022 FYs."
        )
    else:
        esr_status = "historical_scope_not_triggered"
        esr_reqs.append(
            "Post-2022 entities are not subject to recurring standalone ESR notifications per Cabinet Res. 98/2024; verify Corporate Tax substance instead."
        )

    esr_res = DomainObligationFinding(
        domain="esr",
        status=esr_status,
        title="Economic Substance Regulations (Cabinet Res. 57/2020 & Amendment Res. 98/2024)",
        authority="UAE Ministry of Finance / MoEC",
        applicable=esr_relevant and not post_2022,
        requirements=esr_reqs,
        official_source_url="https://u.ae/",
        notes=cfg.esr_amendment_notice,
    )

    # 6. Post-Incorporation Licensing Obligations
    post_reqs = [
        f"Annual Commercial Trade Licence & Establishment Card renewal with {profile.jurisdiction}",
    ]
    if not is_free_zone and profile.employee_count > 0:
        post_reqs.append("MOHRE Wage Protection System (WPS) payroll registration")
    if (
        "dmcc" in jur_low
        or "difc" in jur_low
        or qfzp_eligible
        or profile.has_audited_financial_statements
    ):
        post_reqs.append(
            "Annual Audited Financial Statements submission by authority-approved auditor"
        )
    if not is_free_zone:
        post_reqs.append("Ejari Commercial Lease annual renewal")

    post_res = DomainObligationFinding(
        domain="licensing_and_post_incorporation",
        status="mandatory",
        title="Post-Incorporation Licensing, Audit, Establishment Card & Employment Obligations",
        authority=profile.jurisdiction,
        applicable=True,
        requirements=post_reqs,
        official_source_url="https://www.investindubai.gov.ae/",
    )

    return ComplianceDomainReport(
        evaluated_profile=profile,
        corporate_tax=ct_res,
        vat=vat_res,
        ubo=ubo_res,
        aml_kyc=aml_res,
        esr=esr_res,
        licensing_and_post_incorporation=post_res,
        official_verification=official_verification,
        citations=official_verification.verified_citations if official_verification else [],
    )
