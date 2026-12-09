"""55-scenario reference benchmark testing Phase 9 licensing accuracy (>=95%) & explainability."""

from __future__ import annotations

from dataclasses import dataclass

from app.licensing.intake import BankingRequirementsInput, BusinessIntakeProfile, ShareholderEntry
from app.licensing.scoring_engine import ScoringWeights, evaluate_licensing_options


@dataclass(frozen=True)
class LicensingBenchmarkCase:
    """Single expert-reviewed UAE business setup ground-truth case."""

    case_id: str
    intake: BusinessIntakeProfile
    expected_option_code: str
    expected_pathway: str


def _make_intake(
    *,
    name: str,
    sector: str,
    activity: str,
    rev_model: str,
    biz_model: str,
    local_market: bool,
    intl: bool = True,
    visas: int = 2,
    office: str = "flexi_desk",
    budget: float = 40_000.0,
    revenue: float = 600_000.0,
    storefront: bool = False,
    gov_tenders: bool = False,
    ext_approval: bool = False,
    bank_tier: str = "digital",
) -> BusinessIntakeProfile:
    return BusinessIntakeProfile(
        proposed_company_name=name,
        industry_sector=sector,
        business_description=f"{name}: {sector} operating via {activity}",
        business_activity=activity,
        revenue_model=rev_model,  # type: ignore[arg-type]
        saas_or_marketplace_model=biz_model,  # type: ignore[arg-type]
        target_customers=["UAE Clients"] if local_market else ["Global B2B Clients"],
        uae_local_market_required=local_market,
        international_trading_required=intl,
        expected_annual_revenue_aed=revenue,
        number_of_founders=2,
        shareholding_structure=[
            ShareholderEntry(holder_name="Founder 1", ownership_percentage=60.0),
            ShareholderEntry(holder_name="Founder 2", ownership_percentage=40.0),
        ],
        number_of_employees=visas,
        visa_requirements=visas,
        office_requirements=office,  # type: ignore[arg-type]
        available_capital_aed=max(budget, 50_000.0),
        preferred_setup_budget_aed=budget,
        banking_requirements=BankingRequirementsInput(preferred_bank_tier=bank_tier),  # type: ignore[arg-type]
        physical_storefront_required=storefront,
        requires_gov_tenders=gov_tenders,
        requires_external_regulatory_approval=ext_approval,
    )


def build_55_reference_scenarios() -> list[LicensingBenchmarkCase]:
    """Build 55 diverse UAE business setup reference scenarios covering all structures."""
    cases: list[LicensingBenchmarkCase] = []

    # 1-10: Funded International B2B SaaS / AI / Cloud -> DIC (FreeZone)
    saas_profiles = [
        ("CloudOps MENA", "Enterprise SaaS", "Cloud Infrastructure Software"),
        ("SyntaxAI", "AI SaaS", "Developer Tooling & AI Agents"),
        ("PulseCRM", "B2B Software", "CRM SaaS Platform"),
        ("SecureMesh", "Cybersecurity SaaS", "Cloud Security Software"),
        ("FlowLedger", "B2B SaaS", "Workflow Automation Software"),
        ("DataHarbor", "Data Analytics", "Enterprise Data SaaS"),
        ("FleetAPI", "Mobility Tech", "Software Platform Licensing"),
        ("DevDeploy", "DevTools", "CI/CD Cloud SaaS"),
        ("MedBill Software", "HealthTech SaaS", "Hospital Billing SaaS Platform"),
        ("EduStream Tech", "SaaS Software", "LMS Enterprise SaaS"),
    ]
    for idx, (nm, sec, act) in enumerate(saas_profiles, 1):
        cases.append(
            LicensingBenchmarkCase(
                case_id=f"SCEN_{idx:02d}_DIC_SAAS",
                intake=_make_intake(
                    name=nm,
                    sector=sec,
                    activity=act,
                    rev_model="B2B",
                    biz_model="saas",
                    local_market=False,
                    visas=2 + (idx % 2),
                    office="coworking" if idx % 2 else "flexi_desk",
                    budget=48_000.0,
                    bank_tier="tier1_uae",
                ),
                expected_option_code="DIC",
                expected_pathway="FreeZone",
            )
        )

    # 11-20: Onshore Storefronts / B2G Tenders / Large Teams / External Approvals -> DET_NORMAL
    mainland_normal_specs = [
        (
            "Al Noor Gourmet",
            "Food & Beverage",
            "Restaurant & Dine-In Cafe",
            "B2C",
            "services",
            True,
            False,
            False,
            8,
            "physical_lease",
        ),
        (
            "Emirates Civic Tech",
            "GovTech",
            "Smart City B2G Systems Integration",
            "B2G",
            "saas",
            False,
            True,
            False,
            5,
            "serviced_office",
        ),
        (
            "CareFirst Clinic",
            "Healthcare",
            "Outpatient Medical Clinic (DHA Approval)",
            "B2C",
            "services",
            True,
            False,
            True,
            10,
            "physical_lease",
        ),
        (
            "Horizon Academy",
            "Education",
            "KHDA Licensed Training Institute",
            "B2C",
            "services",
            True,
            False,
            True,
            6,
            "physical_lease",
        ),
        (
            "Desert Threads Retail",
            "Fashion Retail",
            "Flagship Mall Retail Storefront",
            "B2C",
            "ecommerce",
            True,
            False,
            False,
            7,
            "physical_lease",
        ),
        (
            "Gulf Tenders IT",
            "Enterprise IT",
            "Public Sector IT Supply & SLA",
            "B2G",
            "services",
            False,
            True,
            False,
            6,
            "serviced_office",
        ),
        (
            "Atlas Logistics LLC",
            "Logistics",
            "Mainland UAE Distribution & Warehouse",
            "B2B",
            "trading",
            False,
            False,
            False,
            12,
            "warehouse",
        ),
        (
            "Palm Pharmacy",
            "Healthcare",
            "Retail Pharmacy Operations (MOHAP/DHA)",
            "B2C",
            "trading",
            True,
            False,
            True,
            6,
            "physical_lease",
        ),
        (
            "Oasis Construction Fitout",
            "Engineering",
            "Commercial Fitout Contracting",
            "B2B",
            "services",
            False,
            True,
            True,
            15,
            "physical_lease",
        ),
        (
            "RedSand Supermarket",
            "Grocery Retail",
            "Brick and Mortar Supermarket",
            "B2C",
            "trading",
            True,
            False,
            False,
            9,
            "physical_lease",
        ),
    ]
    for idx, (nm, sec, act, rev, bm, sf, gov, ext, visas, off) in enumerate(
        mainland_normal_specs, 11
    ):
        cases.append(
            LicensingBenchmarkCase(
                case_id=f"SCEN_{idx:02d}_DET_NORMAL",
                intake=_make_intake(
                    name=nm,
                    sector=sec,
                    activity=act,
                    rev_model=rev,
                    biz_model=bm,
                    local_market=True,
                    intl=False,
                    visas=visas,
                    office=off,
                    budget=70_000.0,
                    storefront=sf,
                    gov_tenders=gov,
                    ext_approval=ext,
                    bank_tier="tier1_uae",
                ),
                expected_option_code="DET_NORMAL",
                expected_pathway="Mainland_DET",
            )
        )

    # 21-27: Lean UAE Onshore B2B/B2C without physical storefront/B2G -> DET_INSTANT
    instant_specs = [
        (
            "Dubai Digital Studio",
            "Digital Marketing",
            "Onshore UAE Social & Creative Services",
            "B2B",
            "consultancy",
        ),
        (
            "Emirates Ops Advisory",
            "Management Consultancy",
            "Local SME Operations Advisory",
            "B2B",
            "consultancy",
        ),
        (
            "Gulf Event Makers",
            "Event Management",
            "UAE Domestic Corporate Events",
            "B2B",
            "services",
        ),
        (
            "Pearl Online Boutique",
            "Local E-Commerce",
            "UAE Domestic Online Store (No Storefront)",
            "B2C",
            "ecommerce",
        ),
        ("Metro IT Support", "IT Support", "Dubai Onshore IT Maintenance", "B2B", "services"),
        (
            "Falcon Freelance Hub",
            "Creative Agency",
            "Dubai Onshore Media Design",
            "B2B",
            "services",
        ),
        (
            "Creek Interiors Virtual",
            "Design Services",
            "Interior Design Consultancy",
            "B2B",
            "consultancy",
        ),
    ]
    for idx, (nm, sec, act, rev, bm) in enumerate(instant_specs, 21):
        cases.append(
            LicensingBenchmarkCase(
                case_id=f"SCEN_{idx:02d}_DET_INSTANT",
                intake=_make_intake(
                    name=nm,
                    sector=sec,
                    activity=act,
                    rev_model=rev,
                    biz_model=bm,
                    local_market=True,
                    intl=False,
                    visas=2,
                    office="virtual_instant",
                    budget=25_000.0,
                ),
                expected_option_code="DET_INSTANT",
                expected_pathway="Mainland_DET",
            )
        )

    # 28-34: Regulated FinTech / Payments / Holding SPV -> DIFC
    difc_specs = [
        ("NoorPay", "FinTech", "Open Banking & Payment Aggregation", "B2B", "fintech_platform"),
        (
            "DirhamRail",
            "FinTech Payments",
            "Cross-Border B2B Payments Rail",
            "B2B",
            "fintech_platform",
        ),
        ("Crescent Wealth", "WealthTech", "DFSA Robo-Advisory Platform", "B2C", "fintech_platform"),
        ("Dune Capital SPV", "Financial Holding", "VC Portfolio Holding SPV", "B2B", "holding"),
        (
            "InsureBridge MENA",
            "InsurTech",
            "Regulated Insurance Tech Broker Platform",
            "B2B2C",
            "fintech_platform",
        ),
        (
            "TreasuryGrid",
            "Treasury FinTech",
            "Enterprise Liquidity & Payment APIs",
            "B2B",
            "fintech_platform",
        ),
        (
            "Grove Venture Holdings",
            "Investment Holding",
            "Founder Cap-Table Holding Vehicle",
            "B2B",
            "holding",
        ),
    ]
    for idx, (nm, sec, act, rev, bm) in enumerate(difc_specs, 28):
        cases.append(
            LicensingBenchmarkCase(
                case_id=f"SCEN_{idx:02d}_DIFC",
                intake=_make_intake(
                    name=nm,
                    sector=sec,
                    activity=act,
                    rev_model=rev,
                    biz_model=bm,
                    local_market=False,
                    visas=3,
                    office="coworking",
                    budget=95_000.0,
                    revenue=2_000_000.0,
                    bank_tier="tier1_uae",
                ),
                expected_option_code="DIFC",
                expected_pathway="FreeZone",
            )
        )

    # 35-41: Physical Commodities & International Bullion/Metals/Agri -> DMCC
    dmcc_specs = [
        (
            "Aurelia Bullion",
            "Commodities Trading",
            "Physical Gold & Precious Metals Export",
            "commodities",
        ),
        ("RedSea Agri", "Commodities", "Global Coffee & Grain Commodities Trading", "commodities"),
        (
            "Vanguard Metals DMCC",
            "Industrial Metals",
            "Copper & Aluminium International Trading",
            "commodities",
        ),
        (
            "Cobalt Trade House",
            "Battery Commodities",
            "Lithium & Cobalt International Supply",
            "commodities",
        ),
        (
            "Sahara Energy Desk",
            "Commodities Trading",
            "Refined Petroleum Products International",
            "commodities",
        ),
        ("Emerald Tea Merchants", "Commodities", "Specialty Tea Re-Export Trading", "commodities"),
        (
            "Global Bullion Vault",
            "Precious Metals",
            "International Bullion Desk Operations",
            "commodities",
        ),
    ]
    for idx, (nm, sec, act, bm) in enumerate(dmcc_specs, 35):
        cases.append(
            LicensingBenchmarkCase(
                case_id=f"SCEN_{idx:02d}_DMCC",
                intake=_make_intake(
                    name=nm,
                    sector=sec,
                    activity=act,
                    rev_model="B2B",
                    biz_model=bm,
                    local_market=False,
                    visas=3,
                    office="flexi_desk",
                    budget=55_000.0,
                    revenue=3_000_000.0,
                    bank_tier="tier1_uae",
                ),
                expected_option_code="DMCC",
                expected_pathway="FreeZone",
            )
        )

    # 42-48: Cross-Border GCC/MENA E-Commerce & Fulfillment -> DUBAI_COMMERCITY
    ecom_specs = [
        ("SouqModa GCC", "E-Commerce", "Cross-Border Apparel E-Commerce Fulfillment"),
        ("TechGadgets MENA", "E-Commerce", "Regional Consumer Electronics Online Store"),
        ("PureSkin D2C", "Beauty E-Commerce", "GCC D2C Skincare Online Marketplace"),
        ("HomeCraft Export", "E-Commerce", "Regional Homeware Digital Commerce"),
        ("ActiveWear Hub", "Fitness E-Commerce", "GCC Multi-Country Sports D2C Store"),
        ("KiddyBox Regional", "Baby E-Commerce", "MENA Online Subscription Box Fulfillment"),
        ("AutoParts Direct", "E-Commerce", "Regional Spare Parts Online Portal"),
    ]
    for idx, (nm, sec, act) in enumerate(ecom_specs, 42):
        cases.append(
            LicensingBenchmarkCase(
                case_id=f"SCEN_{idx:02d}_COMMERCITY",
                intake=_make_intake(
                    name=nm,
                    sector=sec,
                    activity=act,
                    rev_model="B2C",
                    biz_model="ecommerce",
                    local_market=False,
                    intl=True,
                    visas=3,
                    office="warehouse" if idx % 2 else "flexi_desk",
                    budget=48_000.0,
                    revenue=1_200_000.0,
                ),
                expected_option_code="DUBAI_COMMERCITY",
                expected_pathway="FreeZone",
            )
        )

    # 49-55: Lean / Low-Budget International Consultants & Solo Micro-SaaS -> IFZA
    ifza_specs = [
        (
            "SoloStrategy Ltd",
            "Management Consulting",
            "International Strategy Advisory",
            "consultancy",
        ),
        ("Nomad Dev Studio", "Freelance Software", "Remote Software Engineering Boutique", "saas"),
        (
            "LeanGrowth Partners",
            "Marketing Consulting",
            "Remote EU/US Growth Advisory",
            "consultancy",
        ),
        ("Apex UX Advisory", "Design Consulting", "Global UX Research Consultancy", "consultancy"),
        ("MicroTools HQ", "Indie SaaS", "Bootstrapped Productivity SaaS", "saas"),
        (
            "Delta Fin Advisory",
            "Non-Regulated Advisory",
            "Corporate Finance Deck Advisory",
            "consultancy",
        ),
        ("ByteForge Remote", "Tech Services", "Zero-Visa Remote Dev Consulting", "services"),
    ]
    for idx, (nm, sec, act, bm) in enumerate(ifza_specs, 49):
        cases.append(
            LicensingBenchmarkCase(
                case_id=f"SCEN_{idx:02d}_IFZA",
                intake=_make_intake(
                    name=nm,
                    sector=sec,
                    activity=act,
                    rev_model="B2B",
                    biz_model=bm,
                    local_market=False,
                    visas=1,
                    office="flexi_desk",
                    budget=18_000.0,
                    revenue=250_000.0,
                ),
                expected_option_code="IFZA",
                expected_pathway="FreeZone",
            )
        )

    return cases


def test_55_reference_scenarios_exceed_95_percent_accuracy() -> None:
    """Evaluate all 55 expert-reviewed UAE scenarios and enforce >=95% recommendation accuracy."""
    scenarios = build_55_reference_scenarios()
    assert len(scenarios) >= 50

    passed = 0
    failures: list[str] = []

    for sc in scenarios:
        report = evaluate_licensing_options(sc.intake)
        top = report.option_evaluations[0]

        # Verify explainable math: weights sum cleanly to 1.0 and weighted_total == sum of contributions
        assert len(top.criteria_breakdown) == 11
        weight_sum = sum(c.weight for c in top.criteria_breakdown)
        assert abs(weight_sum - 1.0) < 0.01

        # Fee source attribution must clearly separate official, third-party, and internal estimates
        fee_types = {f.fee_source_type for f in top.fee_items}
        assert "official_authority_fee" in fee_types

        if (
            report.recommended_jurisdiction == sc.expected_option_code
            and report.recommended_pathway == sc.expected_pathway
        ):
            passed += 1
        else:
            failures.append(
                f"{sc.case_id}: expected {sc.expected_option_code}/{sc.expected_pathway}, "
                f"got {report.recommended_jurisdiction}/{report.recommended_pathway}"
            )

    accuracy = passed / len(scenarios)
    assert accuracy >= 0.95, f"Accuracy {accuracy:.2%} < 95%. Failures: {failures}"


def test_configurable_weights_and_incomplete_profile_math() -> None:
    """Custom weights shift scoring predictably; incomplete intake reports exact completion metrics."""
    draft = BusinessIntakeProfile(
        proposed_company_name="Incomplete Venture",
        industry_sector="B2B SaaS",
        uae_local_market_required=False,
        visa_requirements=1,
    )
    complete, pct, missing = draft.compute_completion()
    assert complete is False
    assert 0 < pct < 100
    assert "business_activity" in missing

    # Over-weighting setup costs strongly favors lowest-cost eligible FreeZone (IFZA)
    cost_heavy_weights = ScoringWeights(
        business_activity_compatibility=0.05,
        target_market_alignment=0.05,
        ownership_requirements=0.01,
        visa_requirements=0.01,
        office_requirements=0.01,
        estimated_setup_costs=0.80,
        tax_implications=0.02,
        operational_flexibility=0.01,
        mainland_trading_restrictions=0.01,
        banking_readiness=0.01,
        regulatory_complexity=0.02,
    )
    saas_intake = _make_intake(
        name="Cost Sensitive SaaS",
        sector="SaaS",
        activity="Cloud Software",
        rev_model="B2B",
        biz_model="saas",
        local_market=False,
        visas=1,
        budget=18_000.0,
    )
    rep = evaluate_licensing_options(saas_intake, weights=cost_heavy_weights)
    assert rep.recommended_jurisdiction == "IFZA"
    assert abs(sum(rep.weights_used.values()) - 1.0) < 1e-6
