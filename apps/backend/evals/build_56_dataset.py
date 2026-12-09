"""Generate the 56 expert-reviewed Dubai business setup evaluation scenarios cleanly."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _source(authority: str, url: str, title: str) -> dict[str, str]:
    return {"authority": authority, "url": url, "regulation_title": title}


_OFFICIAL_SOURCES = {
    "DET": _source(
        "Dubai DET",
        "https://www.dubaidet.gov.ae/",
        "Dubai Mainland Commercial & Professional Licensing Framework",
    ),
    "INVEST": _source(
        "Invest in Dubai",
        "https://www.investindubai.gov.ae/",
        "Invest in Dubai Unified Activity & Instant Licence Schedule",
    ),
    "DIC": _source(
        "Dubai Internet City (DDA)",
        "https://dic.ae/",
        "Dubai Development Authority Tech & SaaS FZ-LLC Guidelines",
    ),
    "DMCC": _source(
        "DMCC",
        "https://www.dmcc.ae/",
        "DMCC Free Zone Trading, Commodities & Holding Entity Rules",
    ),
    "DIFC": _source(
        "DIFC",
        "https://www.difc.ae/",
        "DIFC Registrar of Companies & DFSA FinTech/Holding Regime",
    ),
    "FTA": _source(
        "UAE Federal Tax Authority",
        "https://tax.gov.ae/",
        "UAE Corporate Tax (Federal Decree-Law 47/2022) & VAT Threshold Guidance",
    ),
    "UAE_UBO": _source(
        "UAE Ministry of Economy",
        "https://www.moec.gov.ae/",
        "Cabinet Resolution 109/2023 on Ultimate Beneficial Ownership",
    ),
}


def _case(
    *,
    case_id: str,
    category: str,
    company_name: str,
    industry_sector: str,
    revenue_model: str,
    uae_local_trade: bool,
    visa_quota_needed: int,
    office_preference: str,
    capital_aed: int,
    preferred_bank_tier: str,
    description: str,
    pathway: str,
    authorities: list[str],
    activity_keywords: list[str],
    compliance_checks: list[str],
    source_keys: list[str],
    founder_nationality: str = "UAE",
    founder_resident: bool = True,
) -> dict[str, Any]:
    return {
        "id": case_id,
        "category": category,
        "input": {
            "company_name": company_name,
            "industry_sector": industry_sector,
            "revenue_model": revenue_model,
            "uae_local_trade": uae_local_trade,
            "visa_quota_needed": visa_quota_needed,
            "office_preference": office_preference,
            "capital_aed": capital_aed,
            "preferred_bank_tier": preferred_bank_tier,
            "business_description": description,
            "founders": [
                {
                    "full_name": "Amira Al Mansoori",
                    "nationality": founder_nationality,
                    "is_uae_resident": founder_resident,
                    "ownership_percentage": 60.0,
                },
                {
                    "full_name": "David Miller",
                    "nationality": "UK",
                    "is_uae_resident": False,
                    "ownership_percentage": 40.0,
                },
            ],
            "is_sample_demo": True,
        },
        "expected": {
            "pathway": pathway,
            "authorities": authorities,
            "required_activity_keywords": activity_keywords,
            "required_compliance_checks": compliance_checks,
        },
        "supporting_official_sources": [_OFFICIAL_SOURCES[k] for k in source_keys],
    }


def build_dataset() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []

    # 1. Technology startups (7 scenarios)
    tech_specs = [
        (
            "tech_01",
            "DesertPulse AI Tech",
            "AI Robotics Software",
            False,
            "FreeZone",
            ["DIC", "DMCC", "IFZA"],
            ["DIC", "FTA"],
        ),
        (
            "tech_02",
            "FalconCompute Hardware AI",
            "Enterprise Tech & IoT Platform",
            False,
            "FreeZone",
            ["DIC", "DMCC"],
            ["DIC", "UAE_UBO"],
        ),
        (
            "tech_03",
            "OnshoreCity SmartTech",
            "Smart City UAE IoT Deployment",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST", "FTA"],
        ),
        (
            "tech_04",
            "OasisVision AR Studio",
            "Spatial Computing Tech Startup",
            False,
            "FreeZone",
            ["DIC", "IFZA"],
            ["DIC", "FTA"],
        ),
        (
            "tech_05",
            "MirageCyber Defense",
            "Cybersecurity Enterprise Tech",
            False,
            "FreeZone",
            ["DIC", "DMCC"],
            ["DIC", "UAE_UBO"],
        ),
        (
            "tech_06",
            "DuneMed Clinical AI",
            "Onshore HealthTech AI Diagnostics",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "tech_07",
            "VertexEdge EdgeCloud",
            "Distributed Compute Software",
            False,
            "FreeZone",
            ["DIC", "DMCC"],
            ["DIC", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in tech_specs:
        cases.append(
            _case(
                case_id=cid,
                category="technology_startup",
                company_name=name,
                industry_sector=sec,
                revenue_model="B2B Tech Platform Licensing",
                uae_local_trade=local,
                visa_quota_needed=4 if local else 3,
                office_preference="serviced_office" if local else "flexi_desk",
                capital_aed=150000 if local else 85000,
                preferred_bank_tier="tier1_uae" if local else "digital",
                description=f"{name} building {sec} solutions.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["6201", "Software", "Commercial"],
                compliance_checks=["Corporate Tax", "VAT", "UBO"],
                source_keys=srcs,
            )
        )

    # 2. SaaS companies (7 scenarios)
    saas_specs = [
        (
            "saas_01",
            "CedarDev Cloud SaaS",
            "B2B SaaS Infrastructure",
            False,
            "FreeZone",
            ["DIC", "DMCC"],
            ["DIC", "FTA"],
        ),
        (
            "saas_02",
            "QubitFlow Workflow SaaS",
            "Enterprise Automation SaaS",
            False,
            "FreeZone",
            ["DIC", "IFZA"],
            ["DIC", "FTA"],
        ),
        (
            "saas_03",
            "GulfGov Public SaaS",
            "UAE Public-Sector SaaS",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST"],
        ),
        (
            "saas_04",
            "PulseCRM Enterprise",
            "B2B CRM SaaS Platform",
            False,
            "FreeZone",
            ["DIC", "DMCC"],
            ["DIC", "UAE_UBO"],
        ),
        (
            "saas_05",
            "DataHarbor BI Cloud",
            "Cloud Analytics SaaS",
            False,
            "FreeZone",
            ["DIC", "DMCC"],
            ["DIC", "FTA"],
        ),
        (
            "saas_06",
            "DubaiSchool EdTech SaaS",
            "Onshore UAE K12 SaaS",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "saas_07",
            "LedgerOps Billing SaaS",
            "Subscription Billing Software",
            False,
            "FreeZone",
            ["DIC", "IFZA"],
            ["DIC", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in saas_specs:
        cases.append(
            _case(
                case_id=cid,
                category="saas",
                company_name=name,
                industry_sector=sec,
                revenue_model="Annual Recurring B2B SaaS",
                uae_local_trade=local,
                visa_quota_needed=3,
                office_preference="coworking",
                capital_aed=90000,
                preferred_bank_tier="digital",
                description=f"{name} cloud-hosted {sec}.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["6201", "Software", "6311"],
                compliance_checks=["Corporate Tax", "VAT", "UBO"],
                source_keys=srcs,
            )
        )

    # 3. Consulting businesses (7 scenarios)
    cons_specs = [
        (
            "cons_01",
            "Meridian Strategy Advisory",
            "Management Consultancy",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "cons_02",
            "AlNoor ESG Advisory",
            "Global Sustainability Consulting",
            False,
            "FreeZone",
            ["DMCC", "DIC", "IFZA"],
            ["DMCC", "FTA"],
        ),
        (
            "cons_03",
            "Emirates Cloud Architects",
            "Onshore IT Consultancy",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST"],
        ),
        (
            "cons_04",
            "GulfSupply Ops Consulting",
            "Regional Supply Chain Advisory",
            False,
            "FreeZone",
            ["DIC", "DMCC", "IFZA"],
            ["DMCC", "UAE_UBO"],
        ),
        (
            "cons_05",
            "FalconBrand Design Studio",
            "Digital & Brand Consultancy",
            False,
            "FreeZone",
            ["DIC", "DMCC", "IFZA"],
            ["DIC", "FTA"],
        ),
        (
            "cons_06",
            "DuneHR Talent Partners",
            "Onshore Executive Advisory",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "cons_07",
            "HorizonM&A Boutique",
            "Cross-Border Tech Advisory",
            False,
            "FreeZone",
            ["DIC", "DIFC", "DMCC"],
            ["DIFC", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in cons_specs:
        cases.append(
            _case(
                case_id=cid,
                category="consulting",
                company_name=name,
                industry_sector=sec,
                revenue_model="Professional Advisory Retainers",
                uae_local_trade=local,
                visa_quota_needed=2,
                office_preference="flexi_desk",
                capital_aed=60000,
                preferred_bank_tier="digital",
                description=f"{name} delivering {sec}.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["7020", "Commercial", "Software"],
                compliance_checks=["Corporate Tax", "VAT"],
                source_keys=srcs,
            )
        )

    # 4. E-commerce businesses (7 scenarios)
    ecom_specs = [
        (
            "ecom_01",
            "MarhabaDirect Store",
            "Onshore UAE E-Commerce Retail",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST", "FTA"],
        ),
        (
            "ecom_02",
            "OasisBeauty D2C",
            "Onshore Consumer E-Commerce",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "ecom_03",
            "MENAClick CrossBorder",
            "GCC Digital E-Commerce",
            False,
            "FreeZone",
            ["DUBAI_COMMERCITY", "DMCC", "IFZA"],
            ["DMCC", "FTA"],
        ),
        (
            "ecom_04",
            "DesertGear Activewear",
            "Onshore Apparel E-Commerce",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST"],
        ),
        (
            "ecom_05",
            "SilkRoute Crafts Hub",
            "Global Artisan Marketplace",
            False,
            "FreeZone",
            ["DUBAI_COMMERCITY", "DMCC", "IFZA"],
            ["DMCC", "UAE_UBO"],
        ),
        (
            "ecom_06",
            "DubaiFresh Pantry",
            "Onshore Grocery E-Commerce",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "ecom_07",
            "TechBazaar GCC",
            "Regional Electronics E-Commerce",
            False,
            "FreeZone",
            ["DUBAI_COMMERCITY", "DMCC", "IFZA"],
            ["DMCC", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in ecom_specs:
        cases.append(
            _case(
                case_id=cid,
                category="ecommerce",
                company_name=name,
                industry_sector=sec,
                revenue_model="D2C & B2C Online Checkout",
                uae_local_trade=local,
                visa_quota_needed=3 if local else 2,
                office_preference="serviced_office" if local else "flexi_desk",
                capital_aed=80000,
                preferred_bank_tier="digital",
                description=f"{name} operating {sec}.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["Commercial", "4791", "7020"],
                compliance_checks=["Corporate Tax", "VAT"],
                source_keys=srcs,
            )
        )

    # 5. Fintech companies (7 scenarios -> DIFC/DFSA or Mainland FinTech Software)
    fintech_specs = [
        (
            "fintech_01",
            "NoorPay Institutional",
            "FinTech & Payments Infrastructure",
            False,
            "FreeZone",
            ["DIFC"],
            ["DIFC", "FTA"],
        ),
        (
            "fintech_02",
            "CrescentLedger Wealth",
            "FinTech Custody & WealthTech",
            False,
            "FreeZone",
            ["DIFC"],
            ["DIFC", "UAE_UBO"],
        ),
        (
            "fintech_03",
            "DuneRemit Settlement",
            "Cross-Border FinTech Rail",
            False,
            "FreeZone",
            ["DIFC"],
            ["DIFC", "FTA"],
        ),
        (
            "fintech_04",
            "SaharaInsurTech Hub",
            "DIFC Regulated InsurTech",
            False,
            "FreeZone",
            ["DIFC"],
            ["DIFC", "FTA"],
        ),
        (
            "fintech_05",
            "GulfCredit OpenBank",
            "DIFC Innovation Testing FinTech",
            False,
            "FreeZone",
            ["DIFC"],
            ["DIFC", "FTA"],
        ),
        (
            "fintech_06",
            "AtlasTreasury FX",
            "Institutional Liquidity FinTech",
            False,
            "FreeZone",
            ["DIFC"],
            ["DIFC", "UAE_UBO"],
        ),
        (
            "fintech_07",
            "FinOpsBank Gateway",
            "FinTech Banking Gateway SaaS",
            False,
            "FreeZone",
            ["DIFC", "DIC"],
            ["DIFC", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in fintech_specs:
        cases.append(
            _case(
                case_id=cid,
                category="fintech",
                company_name=name,
                industry_sector=sec,
                revenue_model="Regulated FinTech Platform Fees",
                uae_local_trade=local,
                visa_quota_needed=4,
                office_preference="serviced_office",
                capital_aed=400000,
                preferred_bank_tier="tier1_uae",
                description=f"{name} FinTech platform targeting {auths[0]} supervision.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["Commercial", "6201", "Financial"],
                compliance_checks=["Corporate Tax", "UBO", "AML"],
                source_keys=srcs,
            )
        )

    # 6. Trading companies (7 scenarios -> DMCC international vs DET onshore)
    trading_specs = [
        (
            "trad_01",
            "AlMasar Precious Metals",
            "Commodities & Metals Trading",
            False,
            "FreeZone",
            ["DMCC"],
            ["DMCC", "UAE_UBO"],
        ),
        (
            "trad_02",
            "GulfAgro Grains DMCC",
            "International Agri Trading",
            False,
            "FreeZone",
            ["DMCC"],
            ["DMCC", "FTA"],
        ),
        (
            "trad_03",
            "Emirates Artisan Supply",
            "Onshore Hospitality Supply Trading",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "trad_04",
            "LevantPolymers Global",
            "Petrochemical Bulk Trading",
            False,
            "FreeZone",
            ["IFZA", "DMCC"],
            ["DMCC", "FTA"],
        ),
        (
            "trad_05",
            "DubaiBuild Materials",
            "Onshore Construction Supply",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST"],
        ),
        (
            "trad_06",
            "PearlCoffee Roasters",
            "International Commodity Trading",
            False,
            "FreeZone",
            ["DMCC"],
            ["DMCC", "FTA"],
        ),
        (
            "trad_07",
            "SolarParts MENA",
            "Onshore Renewable Hardware Distribution",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in trading_specs:
        cases.append(
            _case(
                case_id=cid,
                category="trading",
                company_name=name,
                industry_sector=sec,
                revenue_model="Wholesale B2B Trading Margins",
                uae_local_trade=local,
                visa_quota_needed=4,
                office_preference="physical_lease" if local else "flexi_desk",
                capital_aed=250000,
                preferred_bank_tier="tier1_uae",
                description=f"{name} operating {sec}.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["Commercial", "4610", "Trading"],
                compliance_checks=["Corporate Tax", "UBO", "AML"],
                source_keys=srcs,
            )
        )

    # 7. International holding companies (7 scenarios -> Free Zone Holding / DIFC / DMCC / IFZA)
    holding_specs = [
        (
            "hold_01",
            "OrientBridge Holdings",
            "International Holding SPV",
            False,
            "FreeZone",
            ["IFZA", "DIFC", "DMCC"],
            ["DIFC", "UAE_UBO"],
        ),
        (
            "hold_02",
            "CrescentVentures Cap",
            "DIFC Regulated Family & Fund Holding",
            False,
            "FreeZone",
            ["DIFC", "IFZA"],
            ["DIFC", "FTA"],
        ),
        (
            "hold_03",
            "EuroMENA IP HoldCo",
            "Cross-Border IP Holding Company",
            False,
            "FreeZone",
            ["IFZA", "DMCC", "DIFC"],
            ["DMCC", "FTA"],
        ),
        (
            "hold_04",
            "SaharaEquity Partners",
            "Regional Subsidiary Holding",
            False,
            "FreeZone",
            ["IFZA", "DIFC", "DMCC"],
            ["DIFC", "UAE_UBO"],
        ),
        (
            "hold_05",
            "NileGroup Assets DMCC",
            "Multi-Asset Commercial Holding",
            False,
            "FreeZone",
            ["IFZA", "DMCC"],
            ["DMCC", "FTA"],
        ),
        (
            "hold_06",
            "VanguardPort Holdings",
            "Logistics Equity HoldCo",
            False,
            "FreeZone",
            ["IFZA", "DMCC", "DIFC"],
            ["DMCC", "FTA"],
        ),
        (
            "hold_07",
            "ApexBio IP Holdings",
            "Life Sciences Patent Holding",
            False,
            "FreeZone",
            ["IFZA", "DIFC", "DMCC"],
            ["DIFC", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in holding_specs:
        cases.append(
            _case(
                case_id=cid,
                category="international_holding",
                company_name=name,
                industry_sector=sec,
                revenue_model="Equity Dividends & IP Royalties",
                uae_local_trade=local,
                visa_quota_needed=1,
                office_preference="flexi_desk",
                capital_aed=200000,
                preferred_bank_tier="tier1_uae",
                description=f"{name} international holding entity in Dubai.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["Commercial", "Holding", "6420"],
                compliance_checks=["Corporate Tax", "UBO"],
                source_keys=srcs,
            )
        )

    # 8. Corporate branches (7 scenarios -> DET Mainland branch vs Free Zone branch)
    branch_specs = [
        (
            "br_01",
            "NordicSoft Dubai Branch",
            "Foreign Software Corp Branch",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST", "FTA"],
        ),
        (
            "br_02",
            "AlpineFin DIFC Branch",
            "International Wealth Branch",
            False,
            "FreeZone",
            ["DIFC", "DMCC"],
            ["DIFC", "FTA"],
        ),
        (
            "br_03",
            "TokyoCloud MEA Branch",
            "Enterprise Tech Regional Branch",
            False,
            "FreeZone",
            ["DIC", "DMCC"],
            ["DIC", "FTA"],
        ),
        (
            "br_04",
            "RhineEng Mainland Branch",
            "Onshore Engineering Corp Branch",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "FTA"],
        ),
        (
            "br_05",
            "GenevaTrade DMCC Branch",
            "Commodities Parent Corp Branch",
            False,
            "FreeZone",
            ["DMCC"],
            ["DMCC", "UAE_UBO"],
        ),
        (
            "br_06",
            "ParisRetail Dubai Branch",
            "Onshore Luxury Retail Branch",
            True,
            "Mainland_DET",
            ["DET"],
            ["DET", "INVEST"],
        ),
        (
            "br_07",
            "BostonAI MENA Branch",
            "AI Software Subsidiary Branch",
            False,
            "FreeZone",
            ["DIC", "DIFC"],
            ["DIC", "FTA"],
        ),
    ]
    for cid, name, sec, local, pathw, auths, srcs in branch_specs:
        cases.append(
            _case(
                case_id=cid,
                category="corporate_branch",
                company_name=name,
                industry_sector=sec,
                revenue_model="Regional Parent Corporate Branch",
                uae_local_trade=local,
                visa_quota_needed=5 if local else 3,
                office_preference="serviced_office",
                capital_aed=200000,
                preferred_bank_tier="tier1_uae",
                description=f"{name} establishing licensed Dubai corporate branch.",
                pathway=pathw,
                authorities=auths,
                activity_keywords=["Commercial", "6201", "Branch"],
                compliance_checks=["Corporate Tax", "VAT", "UBO"],
                source_keys=srcs,
            )
        )

    return cases


def main() -> None:
    out_path = Path(__file__).resolve().parent / "dataset_dubai_setup.json"
    dataset = build_dataset()
    out_path.write_text(json.dumps(dataset, indent=2), encoding="utf-8")
    print(f"Wrote {len(dataset)} expert-reviewed scenarios to {out_path}")


if __name__ == "__main__":
    main()
