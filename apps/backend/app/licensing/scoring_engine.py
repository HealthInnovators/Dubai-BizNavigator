"""Explainable configurable weighted scoring engine for UAE business licensing."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.agents.contracts import (
    JurisdictionOptionAnalysis,
    LicensingRecommendation,
    RegulatoryCitation,
)
from app.licensing.intake import BusinessIntakeProfile
from app.licensing.jurisdiction_catalog import AUTHORITY_PROFILES, AuthorityProfile, FeeLineItem


class ScoringWeights(BaseModel):
    """Configurable normalized scoring weights across all 11 Phase 9 Section 3 dimensions."""

    business_activity_compatibility: float = Field(default=0.16, ge=0.0, le=1.0)
    target_market_alignment: float = Field(default=0.15, ge=0.0, le=1.0)
    ownership_requirements: float = Field(default=0.08, ge=0.0, le=1.0)
    visa_requirements: float = Field(default=0.09, ge=0.0, le=1.0)
    office_requirements: float = Field(default=0.08, ge=0.0, le=1.0)
    estimated_setup_costs: float = Field(default=0.11, ge=0.0, le=1.0)
    tax_implications: float = Field(default=0.08, ge=0.0, le=1.0)
    operational_flexibility: float = Field(default=0.07, ge=0.0, le=1.0)
    mainland_trading_restrictions: float = Field(default=0.08, ge=0.0, le=1.0)
    banking_readiness: float = Field(default=0.05, ge=0.0, le=1.0)
    regulatory_complexity: float = Field(default=0.05, ge=0.0, le=1.0)

    def normalized(self) -> dict[str, float]:
        """Return strictly normalized criterion weights summing to 1.0."""
        raw = self.model_dump()
        total = sum(raw.values())
        if total <= 0.0:
            equal = 1.0 / len(raw)
            return dict.fromkeys(raw, equal)
        return {k: float(v) / total for k, v in raw.items()}


class CriterionScoreDetail(BaseModel):
    """Transparent calculation trace for one scoring criterion."""

    criterion: str
    weight: float
    raw_score: float = Field(ge=0.0, le=100.0)
    weighted_contribution: float
    evidence: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    formula_explanation: str


class EvaluatedJurisdictionResult(BaseModel):
    """Full explainable evaluation for a single Dubai Mainland or Free Zone option."""

    option_code: str
    authority_code: str
    authority_name: str
    jurisdiction_type: Literal["Mainland_DET", "FreeZone"]
    entity_structure: str
    licence_type: str
    det_pathway: str | None = None
    eligible: bool = True
    eligibility_reason: str = "Compatible with declared business activity and operating model."
    weighted_total_score: float = Field(ge=0.0, le=100.0)
    criteria_breakdown: list[CriterionScoreDetail] = Field(default_factory=list)
    fee_items: list[FeeLineItem] = Field(default_factory=list)
    official_fees_aed_min: float = 0.0
    official_fees_aed_max: float = 0.0
    third_party_fees_aed_min: float = 0.0
    third_party_fees_aed_max: float = 0.0
    internal_estimates_aed_min: float = 0.0
    internal_estimates_aed_max: float = 0.0
    estimated_total_aed_min: float = 0.0
    estimated_total_aed_max: float = 0.0
    visa_capacity: int
    office_requirement: str
    expected_processing_timeline: str
    tax_considerations: str
    trading_restrictions: str
    advantages: list[str] = Field(default_factory=list)
    disadvantages: list[str] = Field(default_factory=list)
    official_url: str


class LicensingAnalysisReport(BaseModel):
    """Complete Phase 9 recommendation matrix, cost attribution & founder explanation."""

    recommended_jurisdiction: str
    recommended_authority: str
    recommended_pathway: Literal["Mainland_DET", "FreeZone"]
    recommended_licence_type: str
    alternative_jurisdictions: list[str] = Field(default_factory=list)
    eligible_activities: list[str] = Field(default_factory=list)
    option_evaluations: list[EvaluatedJurisdictionResult] = Field(default_factory=list)
    estimated_setup_cost_range: dict[str, Any] = Field(default_factory=dict)
    visa_capacity: int
    office_requirements: str
    expected_processing_timeline: str
    tax_considerations: str
    trading_restrictions: str
    advantages: list[str] = Field(default_factory=list)
    disadvantages: list[str] = Field(default_factory=list)
    supporting_citations: list[RegulatoryCitation] = Field(default_factory=list)
    weights_used: dict[str, float] = Field(default_factory=dict)
    recommendation_explanation: str
    trade_offs_accepted: list[str] = Field(default_factory=list)
    markdown_matrix: str
    evaluated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


def _resolve_activity_key(intake: BusinessIntakeProfile) -> str:
    text = (
        f"{intake.industry_sector} {intake.business_activity} "
        f"{intake.business_description} {intake.saas_or_marketplace_model}"
    ).lower()
    cleaned_text = text.replace("no storefront", "")
    if any(
        k in cleaned_text for k in ("fintech", "payment", "banking", "wealth", "dfsa", "remittance")
    ):
        return "fintech_platform"
    if any(
        k in cleaned_text for k in ("commodit", "gold", "metals", "bullion", "grain", "oil trading")
    ):
        return "commodities"
    if intake.saas_or_marketplace_model == "saas" or any(
        k in cleaned_text for k in ("saas", "software", "cloud", "developer tool")
    ):
        if (
            not intake.physical_storefront_required
            and not intake.requires_external_regulatory_approval
        ):
            return "saas"
    if intake.physical_storefront_required or any(
        k in cleaned_text
        for k in (
            "restaurant",
            "cafe",
            "storefront",
            "salon",
            "clinic",
            "hospital",
            "school",
            "kindergarten",
            "retail shop",
        )
    ):
        return "physical_storefront"
    if any(k in cleaned_text for k in ("ecommerce", "e-commerce", "online store", "d2c")):
        return "ecommerce"
    if "marketplace" in cleaned_text or intake.saas_or_marketplace_model == "marketplace":
        return "marketplace"
    if any(k in cleaned_text for k in ("ai ", "ai-", "tech")):
        return "saas"
    if any(k in cleaned_text for k in ("holding", "spv", "investment vehicle")):
        return "holding"
    if any(k in cleaned_text for k in ("consult", "advisory", "management", "marketing", "agency")):
        return "consultancy"
    if any(k in cleaned_text for k in ("trading", "import", "export", "wholesale", "distributor")):
        return "trading"
    return intake.saas_or_marketplace_model or "services"


def _evaluate_eligibility(
    opt: AuthorityProfile,
    intake: BusinessIntakeProfile,
    activity_key: str,
) -> tuple[bool, str]:
    if intake.physical_storefront_required or activity_key == "physical_storefront":
        if not opt.supports_physical_storefront:
            return False, (
                f"{opt.authority_code} does not license brick-and-mortar retail, F&B, healthcare clinics, or schools; Mainland DET Normal required."
            )
    if intake.requires_gov_tenders or intake.revenue_model == "B2G":
        if not opt.supports_gov_tenders:
            return False, (
                f"{opt.option_code} cannot directly bid on UAE onshore government tenders (B2G) without a DET Normal Mainland entity."
            )
    if (
        intake.requires_external_regulatory_approval
        and not opt.supports_external_ministry_approvals
    ):
        return False, (
            f"{opt.option_code} does not handle regulated external ministry / sectoral pre-approvals; choose DET Normal or specialized authority."
        )
    if activity_key in opt.unsupported_activities:
        return False, (
            f"Declared activity '{activity_key}' falls outside {opt.authority_code} permitted schedule."
        )
    if intake.visa_requirements > opt.max_visa_capacity:
        return False, (
            f"Requested visa quota ({intake.visa_requirements}) exceeds {opt.option_code} ceiling ({opt.max_visa_capacity})."
        )
    return (
        True,
        f"Activity '{activity_key}' and operational scope supported by {opt.authority_code}.",
    )


def _score_criterion(
    *,
    criterion: str,
    weight: float,
    raw_score: float,
    evidence: list[str],
    assumptions: list[str],
    formula: str,
) -> CriterionScoreDetail:
    clamped = max(0.0, min(100.0, float(raw_score)))
    return CriterionScoreDetail(
        criterion=criterion,
        weight=round(weight, 4),
        raw_score=round(clamped, 2),
        weighted_contribution=round(clamped * weight, 4),
        evidence=evidence,
        assumptions=assumptions,
        formula_explanation=formula,
    )


def evaluate_licensing_options(
    intake: BusinessIntakeProfile,
    *,
    weights: ScoringWeights | None = None,
    citations: list[RegulatoryCitation] | None = None,
) -> LicensingAnalysisReport:
    """Run transparent weighted scoring across Mainland DET (Instant/Normal) and Free Zones."""
    norm_weights = (weights or ScoringWeights()).normalized()
    activity_key = _resolve_activity_key(intake)
    budget = float(
        intake.preferred_setup_budget_aed
        if intake.preferred_setup_budget_aed is not None
        else (intake.available_capital_aed or 40_000.0)
    )
    visas = intake.visa_requirements
    text_blob = (
        f"{intake.industry_sector} {intake.business_activity} {intake.business_description}".lower()
    )

    evaluated: list[EvaluatedJurisdictionResult] = []

    for opt in AUTHORITY_PROFILES:
        eligible, elig_reason = _evaluate_eligibility(opt, intake, activity_key)
        off_min = sum(
            f.min_aed for f in opt.fee_items if f.fee_source_type == "official_authority_fee"
        )
        off_max = sum(
            f.max_aed for f in opt.fee_items if f.fee_source_type == "official_authority_fee"
        )
        tp_min = sum(
            f.min_aed for f in opt.fee_items if f.fee_source_type == "third_party_quoted_fee"
        )
        tp_max = sum(
            f.max_aed for f in opt.fee_items if f.fee_source_type == "third_party_quoted_fee"
        )
        int_min = sum(f.min_aed for f in opt.fee_items if f.fee_source_type == "internal_estimate")
        int_max = sum(f.max_aed for f in opt.fee_items if f.fee_source_type == "internal_estimate")
        tot_min = off_min + tp_min + int_min
        tot_max = off_max + tp_max + int_max

        details: list[CriterionScoreDetail] = []

        # 1. Business Activity Compatibility
        if not eligible:
            act_score = 15.0
            act_formula = "Incompatible / excluded under authority activity schedule -> 15.0"
        elif activity_key in opt.supported_activities:
            bonus = 0.0
            if opt.option_code == "DIC" and activity_key == "saas":
                bonus = 6.0
            elif opt.option_code == "DMCC" and activity_key == "commodities":
                bonus = 6.0
            elif opt.option_code == "DIFC" and activity_key in {"fintech_platform", "holding"}:
                bonus = 6.0
            elif opt.option_code == "DUBAI_COMMERCITY" and activity_key == "ecommerce":
                bonus = 8.0
            elif opt.option_code == "DET_NORMAL" and activity_key == "physical_storefront":
                bonus = 6.0
            act_score = min(100.0, 92.0 + bonus)
            act_formula = f"Primary support for '{activity_key}' (+specialist cluster bonus={bonus}) -> {act_score}"
        else:
            act_score = 72.0
            act_formula = f"General commercial support for '{activity_key}' -> 72.0"

        details.append(
            _score_criterion(
                criterion="business_activity_compatibility",
                weight=norm_weights["business_activity_compatibility"],
                raw_score=act_score,
                evidence=[elig_reason, f"Official portal: {opt.official_url}"],
                assumptions=[f"Resolved primary business activity category: {activity_key}"],
                formula=act_formula,
            )
        )

        # 2. Target Market Alignment
        wants_local = (
            intake.uae_local_market_required
            or intake.requires_gov_tenders
            or intake.physical_storefront_required
            or intake.revenue_model == "B2G"
        )
        if wants_local:
            if opt.jurisdiction_type == "Mainland_DET":
                mkt_score = (
                    98.0 if opt.supports_gov_tenders or not intake.requires_gov_tenders else 40.0
                )
                mkt_formula = (
                    "Onshore UAE B2B/B2C/B2G aligned directly with DET Mainland -> high fit"
                )
            else:
                mkt_score = 32.0
                mkt_formula = "Onshore UAE trade needed -> Free Zone restricted from direct onshore invoicing -> 32.0"
        else:
            if opt.jurisdiction_type == "FreeZone":
                mkt_score = 95.0
                mkt_formula = (
                    "International / export-first operating model aligned with Free Zone -> 95.0"
                )
            else:
                mkt_score = 68.0
                mkt_formula = "International-only B2B can use Mainland but loses Free Zone QFZP efficiencies -> 68.0"

        details.append(
            _score_criterion(
                criterion="target_market_alignment",
                weight=norm_weights["target_market_alignment"],
                raw_score=mkt_score,
                evidence=[
                    f"uae_local_market_required={intake.uae_local_market_required}",
                    f"international_trading_required={intake.international_trading_required}",
                    f"revenue_model={intake.revenue_model or 'unspecified'}",
                ],
                assumptions=[
                    "Free Zone entities require local distributor or DET branch for onshore sales."
                ],
                formula=mkt_formula,
            )
        )

        # 3. Ownership Requirements
        own_score = float(opt.foreign_ownership_pct)
        if activity_key in {"holding", "fintech_platform"} and budget >= 65_000.0:
            own_score = 100.0 if opt.option_code == "DIFC" else 82.0
        details.append(
            _score_criterion(
                criterion="ownership_requirements",
                weight=norm_weights["ownership_requirements"],
                raw_score=own_score,
                evidence=[
                    f"foreign_ownership_pct={opt.foreign_ownership_pct}%",
                    f"founders={intake.number_of_founders or len(intake.shareholding_structure) or 1}",
                ],
                assumptions=[
                    "100% foreign ownership permitted across standard commercial/IT UAE pathways post-2021 CCL."
                ],
                formula=f"Direct foreign ownership percentage {opt.foreign_ownership_pct}% -> {own_score}",
            )
        )

        # 4. Visa Requirements
        if visas <= opt.base_visa_capacity:
            visa_score = 96.0
            visa_formula = f"Requested visas ({visas}) fits inside base package ({opt.base_visa_capacity}) -> 96.0"
        elif visas <= opt.max_visa_capacity:
            visa_score = 78.0
            visa_formula = f"Requested visas ({visas}) requires workspace/Ejari upgrade up to max ({opt.max_visa_capacity}) -> 78.0"
        else:
            visa_score = 15.0
            visa_formula = (
                f"Requested visas ({visas}) exceeds authority cap ({opt.max_visa_capacity}) -> 15.0"
            )
        details.append(
            _score_criterion(
                criterion="visa_requirements",
                weight=norm_weights["visa_requirements"],
                raw_score=visa_score,
                evidence=[
                    f"requested_visas={visas}",
                    f"authority_max_visas={opt.max_visa_capacity}",
                ],
                assumptions=["Visa quotas subject to Establishment Card & MOHRE/GDRFA approval."],
                formula=visa_formula,
            )
        )

        # 5. Office Requirements
        if intake.office_requirements in opt.eligible_office_types:
            off_score = 95.0
            off_formula = (
                f"Office preference '{intake.office_requirements}' natively supported -> 95.0"
            )
        elif opt.option_code == "DET_INSTANT" and intake.office_requirements in {
            "physical_lease",
            "serviced_office",
        }:
            off_score = 45.0
            off_formula = (
                "Physical leased office warrants DET Normal LLC rather than virtual Instant -> 45.0"
            )
        else:
            off_score = 52.0
            off_formula = f"Office preference '{intake.office_requirements}' requires alternative lease tier -> 52.0"
        details.append(
            _score_criterion(
                criterion="office_requirements",
                weight=norm_weights["office_requirements"],
                raw_score=off_score,
                evidence=[
                    f"preferred_office={intake.office_requirements}",
                    opt.office_requirement_summary,
                ],
                assumptions=["Ejari lease mandatory from Year 2 for DET Mainland."],
                formula=off_formula,
            )
        )

        # 6. Estimated Setup Costs (Official + Internal + Third-Party Attribution)
        mid_cost = (tot_min + tot_max) / 2.0
        if mid_cost <= budget:
            cost_ratio_bonus = min(10.0, ((budget - mid_cost) / max(budget, 1.0)) * 18.0)
            cost_score = min(100.0, 90.0 + cost_ratio_bonus)
            cost_formula = f"Midpoint est. cost AED {mid_cost:,.0f} fits budget AED {budget:,.0f} -> {cost_score:.1f}"
        else:
            overrun_pct = (mid_cost - budget) / max(budget, 1.0)
            cost_score = max(15.0, 80.0 - overrun_pct * 75.0)
            cost_formula = f"Midpoint est. cost AED {mid_cost:,.0f} exceeds budget AED {budget:,.0f} -> {cost_score:.1f}"
        details.append(
            _score_criterion(
                criterion="estimated_setup_costs",
                weight=norm_weights["estimated_setup_costs"],
                raw_score=cost_score,
                evidence=[
                    f"official_fees=AED {off_min:,.0f}-{off_max:,.0f}",
                    f"internal_estimates=AED {int_min:,.0f}-{int_max:,.0f}",
                    f"third_party_quotes=AED {tp_min:,.0f}-{tp_max:,.0f}",
                ],
                assumptions=[
                    "Fee bands are indicative reference ranges requiring authority fee checkout."
                ],
                formula=cost_formula,
            )
        )

        # 7. Tax Implications
        rev_aed = float(intake.expected_annual_revenue_aed or 400_000.0)
        if opt.jurisdiction_type == "FreeZone" and not wants_local and rev_aed > 375_000.0:
            tax_score = 94.0
            tax_formula = (
                "International Free Zone revenue > AED 375k eligible for 0% QFZP review -> 94.0"
            )
        elif rev_aed <= 375_000.0:
            tax_score = 86.0
            tax_formula = "Expected revenue/profit within AED 375k 0% CT / Small Business Relief window -> 86.0"
        else:
            tax_score = 72.0
            tax_formula = "Subject to 9% UAE Corporate Tax above AED 375,000 taxable profit -> 72.0"
        details.append(
            _score_criterion(
                criterion="tax_implications",
                weight=norm_weights["tax_implications"],
                raw_score=tax_score,
                evidence=[opt.tax_summary, f"expected_annual_revenue_aed={rev_aed:,.0f}"],
                assumptions=[
                    "0% QFZP rate requires satisfying economic substance and FTA qualifying income rules."
                ],
                formula=tax_formula,
            )
        )

        # 8. Operational Flexibility
        flex_score = (
            92.0
            if opt.option_code == "DET_NORMAL"
            else (
                88.0
                if opt.option_code in {"DIC", "IFZA"}
                else (
                    86.0
                    if opt.option_code == "DUBAI_COMMERCITY"
                    else (84.0 if opt.option_code == "DMCC" else 76.0)
                )
            )
        )
        if not eligible:
            flex_score = min(flex_score, 40.0)
        details.append(
            _score_criterion(
                criterion="operational_flexibility",
                weight=norm_weights["operational_flexibility"],
                raw_score=flex_score,
                evidence=[
                    f"processing_days={opt.expected_processing_days_min}-{opt.expected_processing_days_max}"
                ],
                assumptions=[
                    "Evaluates scaling branches, hiring flexibility, and entity expansion options."
                ],
                formula=f"Structural flexibility assessment for {opt.option_code} -> {flex_score}",
            )
        )

        # 9. Mainland Trading Restrictions
        if opt.supports_direct_uae_mainland_trade:
            mtr_score = 100.0 if wants_local else 88.0
            mtr_formula = "Zero Mainland trade restrictions under DET jurisdiction -> high score"
        else:
            mtr_score = 25.0 if wants_local else 78.0
            mtr_formula = "Free Zone onshore restriction penalized sharply when local market needed"
        details.append(
            _score_criterion(
                criterion="mainland_trading_restrictions",
                weight=norm_weights["mainland_trading_restrictions"],
                raw_score=mtr_score,
                evidence=[opt.trading_restrictions],
                assumptions=[
                    "Free Zone entities require DET branch or commercial agent to sell onshore."
                ],
                formula=mtr_formula,
            )
        )

        # 10. Banking Readiness
        bank_tier = intake.banking_requirements.preferred_bank_tier
        tier_boost = 6.0 if (bank_tier == "tier1_uae" and opt.banking_tier_strength >= 85) else 0.0
        bank_score = min(100.0, float(opt.banking_tier_strength) + tier_boost)
        details.append(
            _score_criterion(
                criterion="banking_readiness",
                weight=norm_weights["banking_readiness"],
                raw_score=bank_score,
                evidence=[
                    f"preferred_bank_tier={bank_tier}",
                    f"authority_banking_strength={opt.banking_tier_strength}",
                ],
                assumptions=[
                    "Physical office / Ejari and audited records strengthen Tier-1 UAE bank KYC onboarding."
                ],
                formula=f"Authority banking strength ({opt.banking_tier_strength}) + tier match ({tier_boost}) -> {bank_score}",
            )
        )

        # 11. Regulatory Complexity
        comp_score = float(opt.regulatory_simplicity_score)
        if opt.annual_audit_mandatory and budget < 35_000.0:
            comp_score = max(35.0, comp_score - 12.0)
        if "vara" in text_blob and opt.option_code == "DMCC":
            comp_score += 4.0
        comp_score = min(100.0, comp_score)
        details.append(
            _score_criterion(
                criterion="regulatory_complexity",
                weight=norm_weights["regulatory_complexity"],
                raw_score=comp_score,
                evidence=[f"annual_audit_mandatory={opt.annual_audit_mandatory}"],
                assumptions=["Lower compliance friction scores higher for lean teams."],
                formula=f"Compliance simplicity minus mandatory audit budget friction -> {comp_score}",
            )
        )

        weighted_total = sum(d.weighted_contribution for d in details)
        if not eligible:
            weighted_total = min(weighted_total, 44.0)

        evaluated.append(
            EvaluatedJurisdictionResult(
                option_code=opt.option_code,
                authority_code=opt.authority_code,
                authority_name=opt.authority_name,
                jurisdiction_type=opt.jurisdiction_type,
                entity_structure=opt.entity_structure,
                licence_type=opt.licence_type,
                det_pathway=opt.det_pathway,
                eligible=eligible,
                eligibility_reason=elig_reason,
                weighted_total_score=round(weighted_total, 2),
                criteria_breakdown=details,
                fee_items=list(opt.fee_items),
                official_fees_aed_min=off_min,
                official_fees_aed_max=off_max,
                third_party_fees_aed_min=tp_min,
                third_party_fees_aed_max=tp_max,
                internal_estimates_aed_min=int_min,
                internal_estimates_aed_max=int_max,
                estimated_total_aed_min=tot_min,
                estimated_total_aed_max=tot_max,
                visa_capacity=opt.max_visa_capacity,
                office_requirement=opt.office_requirement_summary,
                expected_processing_timeline=(
                    f"{opt.expected_processing_days_min}-{opt.expected_processing_days_max} business days"
                ),
                tax_considerations=opt.tax_summary,
                trading_restrictions=opt.trading_restrictions,
                advantages=list(opt.advantages),
                disadvantages=list(opt.disadvantages),
                official_url=opt.official_url,
            )
        )

    evaluated.sort(key=lambda r: (1 if r.eligible else 0, r.weighted_total_score), reverse=True)
    top = evaluated[0]
    alternatives = [
        f"{alt.option_code} ({alt.authority_name}, {alt.weighted_total_score}/100)"
        for alt in evaluated[1:4]
    ]

    eligible_activities = (
        ["ISIC4 6201 — Computer Programming Activities", "ISIC4 6311 — SaaS & Cloud Platforms"]
        if activity_key in {"saas", "marketplace"}
        else (
            ["DFSA FinTech / Innovation Financial Technology Services"]
            if activity_key == "fintech_platform"
            else (
                ["E-Commerce Online Storefront & Regional Digital Fulfillment"]
                if activity_key == "ecommerce"
                else (
                    ["Commodities & International Physical B2B Trading"]
                    if activity_key == "commodities"
                    else [
                        f"Commercial / Professional: {intake.business_activity or intake.industry_sector or activity_key}"
                    ]
                )
            )
        )
    )

    runner_up = evaluated[1] if len(evaluated) > 1 else top
    trade_offs = list(top.disadvantages)
    if top.jurisdiction_type == "FreeZone":
        trade_offs.append(
            "Accepts Free Zone onshore trading boundary (cannot invoice UAE onshore consumers/B2G directly without DET branch or local distributor)."
        )
    else:
        trade_offs.append(
            "Accepts 9% Mainland Corporate Tax above AED 375k taxable profit (unless eligible for Small Business Relief) in exchange for unrestricted UAE onshore trade."
        )

    explanation = (
        f"Recommended `{top.option_code}` ({top.authority_name} — {top.licence_type}) with weighted score "
        f"{top.weighted_total_score}/100 over runner-up `{runner_up.option_code}` ({runner_up.weighted_total_score}/100). "
        f"Key drivers: target_market_local={intake.uae_local_market_required}, activity='{activity_key}', "
        f"visa_requirements={visas}, preferred_budget=AED {budget:,.0f}, office='{intake.office_requirements}'."
    )

    rows = "\n".join(
        f"| {o.option_code} ({o.jurisdiction_type}) | {o.licence_type} | "
        f"AED {o.estimated_total_aed_min:,.0f}–{o.estimated_total_aed_max:,.0f} | "
        f"{o.visa_capacity} | {o.expected_processing_timeline} | {'YES' if o.eligible else 'NO'} | {o.weighted_total_score}/100 |"
        for o in evaluated
    )
    cit_list = citations or []
    cit_urls = list(
        dict.fromkeys([c.url for c in cit_list] + [o.official_url for o in evaluated[:5]])
    )
    cit_links = "\n".join(f"- [Official UAE Source]({u})" for u in cit_urls[:6])

    markdown = (
        f"# UAE Licensing Matrix — {intake.proposed_company_name or 'Startup Venture'}\n\n"
        f"**Recommended Option:** `{top.option_code}` — **{top.authority_name}** ({top.licence_type}) | Score: **{top.weighted_total_score}/100**\n\n"
        f"### Explanation & Trade-offs\n{explanation}\n\n"
        "| Option | Licence Type | Total Year-1 Band | Max Visas | Timeline | Eligible | Weighted Score |\n"
        "|---|---|---|---|---|---|---|\n"
        f"{rows}\n\n"
        "### Cost Source Attribution (Recommended Option)\n"
        f"- Official Authority Fees: AED {top.official_fees_aed_min:,.0f}–{top.official_fees_aed_max:,.0f}\n"
        f"- Internal Estimates (Office/Visa/Est. Card): AED {top.internal_estimates_aed_min:,.0f}–{top.internal_estimates_aed_max:,.0f}\n"
        f"- Third-Party Quoted Fees (PRO/Audit/Legal): AED {top.third_party_fees_aed_min:,.0f}–{top.third_party_fees_aed_max:,.0f}\n\n"
        "### Verified Official Sources\n"
        f"{cit_links}\n"
    )

    return LicensingAnalysisReport(
        recommended_jurisdiction=top.option_code,
        recommended_authority=top.authority_code,
        recommended_pathway=top.jurisdiction_type,
        recommended_licence_type=top.licence_type,
        alternative_jurisdictions=alternatives,
        eligible_activities=eligible_activities,
        option_evaluations=evaluated,
        estimated_setup_cost_range={
            "official_fees_aed_min": top.official_fees_aed_min,
            "official_fees_aed_max": top.official_fees_aed_max,
            "internal_estimates_aed_min": top.internal_estimates_aed_min,
            "internal_estimates_aed_max": top.internal_estimates_aed_max,
            "third_party_quotes_aed_min": top.third_party_fees_aed_min,
            "third_party_quotes_aed_max": top.third_party_fees_aed_max,
            "total_aed_min": top.estimated_total_aed_min,
            "total_aed_max": top.estimated_total_aed_max,
        },
        visa_capacity=top.visa_capacity,
        office_requirements=top.office_requirement,
        expected_processing_timeline=top.expected_processing_timeline,
        tax_considerations=top.tax_considerations,
        trading_restrictions=top.trading_restrictions,
        advantages=top.advantages,
        disadvantages=top.disadvantages,
        supporting_citations=cit_list,
        weights_used=norm_weights,
        recommendation_explanation=explanation,
        trade_offs_accepted=trade_offs,
        markdown_matrix=markdown,
    )


def report_to_agent_recommendation(
    report: LicensingAnalysisReport,
    *,
    visas_requested: int,
) -> LicensingRecommendation:
    """Adapt full `LicensingAnalysisReport` into multi-agent `LicensingRecommendation` contract."""
    top = report.option_evaluations[0]
    matrix_items = [
        JurisdictionOptionAnalysis(
            jurisdiction_type=o.jurisdiction_type,
            authority_code=o.authority_code,
            authority_name=o.authority_name,
            entity_structure=o.entity_structure,
            det_pathway=o.det_pathway,
            office_requirement=o.office_requirement,
            max_visa_quota_estimate=o.visa_capacity,
            estimated_setup_cost_aed_min=o.estimated_total_aed_min,
            estimated_setup_cost_aed_max=o.estimated_total_aed_max,
            estimated_annual_renewal_aed=round(o.official_fees_aed_min, 2),
            mainland_trading_restrictions=o.trading_restrictions,
            key_advantages=o.advantages,
            key_limitations=o.disadvantages,
            fit_score=o.weighted_total_score,
        )
        for o in report.option_evaluations
    ]
    cit_urls = list(
        dict.fromkeys(
            [c.url for c in report.supporting_citations if c.is_whitelisted_domain]
            + [o.official_url for o in report.option_evaluations]
        )
    )
    return LicensingRecommendation(
        recommended_pathway=report.recommended_pathway,
        recommended_authority=report.recommended_authority,
        license_category=report.recommended_licence_type,
        activity_mappings=report.eligible_activities,
        comparison_matrix=matrix_items,
        office_guidance=report.office_requirements,
        visa_quota_analysis=(
            f"Requested {visas_requested} visa(s); {top.option_code} supports up to "
            f"{report.visa_capacity} visas ({report.expected_processing_timeline})."
        ),
        mainland_restriction_notes=report.trading_restrictions,
        rationale=report.recommendation_explanation,
        official_source_urls=cit_urls,
        markdown_matrix=report.markdown_matrix,
        is_sample_estimate=True,
    )
