"""Authoritative UAE jurisdiction profiles with rule-grounded eligibility and itemized fee sources."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class FeeLineItem(BaseModel):
    """Single cost component distinguishing official fees from third-party quotes and internal estimates."""

    item_name: str
    min_aed: float = Field(ge=0.0)
    max_aed: float = Field(ge=0.0)
    fee_source_type: Literal[
        "official_authority_fee",
        "third_party_quoted_fee",
        "internal_estimate",
    ]
    frequency: Literal["one_time", "annual"] = "annual"
    notes: str = ""


class AuthorityProfile(BaseModel):
    """Structured capabilities, constraints, and fee schedules per Dubai/UAE jurisdiction option."""

    option_code: str
    authority_code: str
    authority_name: str
    jurisdiction_type: Literal["Mainland_DET", "FreeZone"]
    entity_structure: str
    licence_type: str
    det_pathway: str | None = None
    official_url: str
    supported_activities: tuple[str, ...]
    unsupported_activities: tuple[str, ...]
    eligible_office_types: tuple[str, ...]
    office_requirement_summary: str
    supports_direct_uae_mainland_trade: bool
    supports_gov_tenders: bool
    supports_physical_storefront: bool
    supports_external_ministry_approvals: bool
    foreign_ownership_pct: int = 100
    base_visa_capacity: int
    max_visa_capacity: int
    expected_processing_days_min: int
    expected_processing_days_max: int
    banking_tier_strength: int = Field(ge=1, le=100)
    regulatory_simplicity_score: int = Field(ge=1, le=100)
    annual_audit_mandatory: bool = False
    tax_summary: str
    trading_restrictions: str
    fee_items: tuple[FeeLineItem, ...]
    advantages: tuple[str, ...]
    disadvantages: tuple[str, ...]


AUTHORITY_PROFILES: tuple[AuthorityProfile, ...] = (
    AuthorityProfile(
        option_code="DET_INSTANT",
        authority_code="DET",
        authority_name="Dubai Department of Economy & Tourism (DET — Instant Licence)",
        jurisdiction_type="Mainland_DET",
        entity_structure="Mainland Limited Liability Company (LLC)",
        licence_type="DET Instant Licence",
        det_pathway="Instant Licence (Virtual / Year-1 Ejari Exemption Window)",
        official_url="https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
        supported_activities=(
            "saas",
            "services",
            "ecommerce",
            "consultancy",
            "trading",
            "marketplace",
            "other",
        ),
        unsupported_activities=(
            "fintech_platform",
            "regulated_banking",
            "physical_storefront",
            "healthcare_clinic",
            "education_school",
            "virtual_assets",
        ),
        eligible_office_types=("virtual_instant", "flexi_desk", "coworking"),
        office_requirement_summary="Year-1 Ejari exemption window where eligible; physical Ejari required from Year-2 renewal.",
        supports_direct_uae_mainland_trade=True,
        supports_gov_tenders=False,
        supports_physical_storefront=False,
        supports_external_ministry_approvals=False,
        foreign_ownership_pct=100,
        base_visa_capacity=3,
        max_visa_capacity=3,
        expected_processing_days_min=1,
        expected_processing_days_max=3,
        banking_tier_strength=78,
        regulatory_simplicity_score=90,
        annual_audit_mandatory=False,
        tax_summary="UAE Corporate Tax 9% above AED 375,000 taxable income (Small Business Relief subject to FTA conditions); VAT 5% above AED 375k.",
        trading_restrictions="Permits direct UAE onshore B2B/B2C invoicing; excludes activities needing external NOCs until upgraded to Normal DET.",
        fee_items=(
            FeeLineItem(
                item_name="DET Initial Approval, Trade Name & Instant Licence Fee Band",
                min_aed=12_500.0,
                max_aed=18_500.0,
                fee_source_type="official_authority_fee",
                notes="Indicative DET published service fee range; exact total varies by activity.",
            ),
            FeeLineItem(
                item_name="Establishment Card, MOHRE & Visa Processing Band",
                min_aed=4_500.0,
                max_aed=9_000.0,
                fee_source_type="internal_estimate",
                notes="Depends on inside/outside UAE residency status and quota count.",
            ),
            FeeLineItem(
                item_name="PRO / Registered Correspondence Support (Optional)",
                min_aed=2_000.0,
                max_aed=4_500.0,
                fee_source_type="third_party_quoted_fee",
                notes="Third-party typing / PRO concierge market benchmark.",
            ),
        ),
        advantages=(
            "Rapid 1-3 business day issuance with Year-1 virtual/Ejari exemption where eligible",
            "100% foreign ownership and unrestricted direct UAE mainland invoicing",
            "Lowest Year-1 Mainland upfront overhead for <=3 visa lean operators",
        ),
        disadvantages=(
            "Cannot be used for activities needing external ministry approvals (DFSA/DHA/KHDA) or physical storefronts",
            "Physical Ejari lease becomes mandatory before Year-2 renewal and >3 visa scaling",
        ),
    ),
    AuthorityProfile(
        option_code="DET_NORMAL",
        authority_code="DET",
        authority_name="Dubai Department of Economy & Tourism (DET — Normal Licence)",
        jurisdiction_type="Mainland_DET",
        entity_structure="Mainland Limited Liability Company (LLC)",
        licence_type="DET Normal Commercial / Professional LLC Licence",
        det_pathway="Normal Licence (Ejari Lease Required)",
        official_url="https://www.investindubai.gov.ae/en/business-setup",
        supported_activities=(
            "saas",
            "services",
            "trading",
            "ecommerce",
            "marketplace",
            "consultancy",
            "commodities",
            "other",
        ),
        unsupported_activities=("dfsa_common_law",),
        eligible_office_types=("serviced_office", "physical_lease", "warehouse", "coworking"),
        office_requirement_summary="Registered physical Ejari commercial lease or warehouse mandatory at formation.",
        supports_direct_uae_mainland_trade=True,
        supports_gov_tenders=True,
        supports_physical_storefront=True,
        supports_external_ministry_approvals=True,
        foreign_ownership_pct=100,
        base_visa_capacity=6,
        max_visa_capacity=250,
        expected_processing_days_min=5,
        expected_processing_days_max=14,
        banking_tier_strength=88,
        regulatory_simplicity_score=74,
        annual_audit_mandatory=False,
        tax_summary="9% UAE Corporate Tax above AED 375,000 taxable profit (Small Business Relief subject to revenue threshold); VAT 5% above AED 375k.",
        trading_restrictions="Unrestricted direct onshore trade across all 7 Emirates, physical retail storefronts, warehouses, and B2G government tenders.",
        fee_items=(
            FeeLineItem(
                item_name="DET Normal Commercial/Professional Licence & Chamber Band",
                min_aed=15_500.0,
                max_aed=26_000.0,
                fee_source_type="official_authority_fee",
                notes="Includes activity fee matrix and Knowledge/Innovation dirham charges.",
            ),
            FeeLineItem(
                item_name="MoA Notarization, Ejari Lease Deposit & Visa Allocation Band",
                min_aed=12_000.0,
                max_aed=35_000.0,
                fee_source_type="internal_estimate",
                notes="Scales directly with Ejari office sq.m and employee visa volume.",
            ),
            FeeLineItem(
                item_name="Third-Party Legal Translation / PRO Clearing",
                min_aed=3_500.0,
                max_aed=7_500.0,
                fee_source_type="third_party_quoted_fee",
                notes="Optional third-party legal translation and government liaison quote.",
            ),
        ),
        advantages=(
            "Full direct UAE onshore B2B, B2C, physical retail, branch, and B2G tender rights",
            "Supports regulated sectoral permits (DHA health, KHDA education, Food Control, Municipality)",
            "High visa scaling (~1 visa per 9 sq.m of Ejari commercial premises)",
        ),
        disadvantages=(
            "Requires Ejari office commitment at setup, raising fixed Year-1 cost",
            "9% Corporate Tax applies on taxable profit above AED 375k (no Free Zone QFZP 0% track)",
        ),
    ),
    AuthorityProfile(
        option_code="DIC",
        authority_code="DIC",
        authority_name="Dubai Internet City (Dubai Development Authority)",
        jurisdiction_type="FreeZone",
        entity_structure="Free Zone Limited Liability Company (FZ-LLC)",
        licence_type="DIC / DDA Software & Technology FZ-LLC Licence",
        official_url="https://dda.gov.ae/services/business-setup/",
        supported_activities=("saas", "marketplace", "services", "consultancy", "other"),
        unsupported_activities=(
            "commodities",
            "fintech_platform",
            "physical_storefront",
            "warehouse",
            "trading",
        ),
        eligible_office_types=("flexi_desk", "coworking", "serviced_office", "physical_lease"),
        office_requirement_summary="In5 / DIC coworking desk (up to 3 visas) or fitted DIC campus suite.",
        supports_direct_uae_mainland_trade=False,
        supports_gov_tenders=False,
        supports_physical_storefront=False,
        supports_external_ministry_approvals=False,
        foreign_ownership_pct=100,
        base_visa_capacity=3,
        max_visa_capacity=40,
        expected_processing_days_min=5,
        expected_processing_days_max=10,
        banking_tier_strength=85,
        regulatory_simplicity_score=86,
        annual_audit_mandatory=False,
        tax_summary="Potential 0% QFZP Corporate Tax on Qualifying Income if Free Zone substance & de-minimis rules met; otherwise 9% above AED 375k.",
        trading_restrictions="Focused on international B2B software/cloud/AI export; direct UAE onshore trade requires local distributor or DET branch.",
        fee_items=(
            FeeLineItem(
                item_name="DDA Incorporation, Registration & Software Segment Fee",
                min_aed=20_000.0,
                max_aed=29_000.0,
                fee_source_type="official_authority_fee",
                notes="Published DDA registration and annual technology licence band.",
            ),
            FeeLineItem(
                item_name="DIC Desk / Office & Initial Visa Quota Estimate",
                min_aed=8_000.0,
                max_aed=18_000.0,
                fee_source_type="internal_estimate",
                notes="Coworking/flexi desk tier vs dedicated office lease.",
            ),
        ),
        advantages=(
            "Premier MENA software/AI enterprise cluster with strong Tier-1 UAE corporate banking credibility",
            "QFZP 0% Corporate Tax assessment eligibility for international B2B SaaS revenues",
            "Clean VC cap-table compatibility and 100% foreign ownership",
        ),
        disadvantages=(
            "Does not permit general physical commodity trading, physical retail storefronts, or DFSA regulated finance",
            "Direct onshore UAE B2G/retail trade requires distributor or Mainland branch",
        ),
    ),
    AuthorityProfile(
        option_code="DMCC",
        authority_code="DMCC",
        authority_name="Dubai Multi Commodities Centre (DMCC)",
        jurisdiction_type="FreeZone",
        entity_structure="DMCC Free Zone Company (FZCO)",
        licence_type="DMCC Commercial / Commodities / Crypto-Adjacent Licence",
        official_url="https://www.dmcc.ae/business/setting-up-a-company-in-dmcc",
        supported_activities=(
            "commodities",
            "trading",
            "saas",
            "services",
            "consultancy",
            "marketplace",
            "ecommerce",
        ),
        unsupported_activities=("physical_storefront", "fintech_platform"),
        eligible_office_types=("flexi_desk", "serviced_office", "physical_lease"),
        office_requirement_summary="JLT Flexi-Desk or physical JLT commercial suite.",
        supports_direct_uae_mainland_trade=False,
        supports_gov_tenders=False,
        supports_physical_storefront=False,
        supports_external_ministry_approvals=True,
        foreign_ownership_pct=100,
        base_visa_capacity=3,
        max_visa_capacity=80,
        expected_processing_days_min=7,
        expected_processing_days_max=15,
        banking_tier_strength=92,
        regulatory_simplicity_score=76,
        annual_audit_mandatory=True,
        tax_summary="Potential 0% QFZP Corporate Tax on Qualifying Commodities/Free Zone Income if substance & audit requirements met.",
        trading_restrictions="International cross-border and Free Zone trading permitted; direct UAE onshore physical retail requires local distributor/DET branch.",
        fee_items=(
            FeeLineItem(
                item_name="DMCC Application, Registration & Licence Fee",
                min_aed=24_000.0,
                max_aed=34_000.0,
                fee_source_type="official_authority_fee",
                notes="DMCC official incorporation and annual licence schedule.",
            ),
            FeeLineItem(
                item_name="JLT Flexi-Desk / Office Lease & Visa Package Estimate",
                min_aed=9_000.0,
                max_aed=20_000.0,
                fee_source_type="internal_estimate",
                notes="Scales from Flexi-Desk up to Multi-Visa JLT physical unit.",
            ),
            FeeLineItem(
                item_name="Mandatory Annual Approved Auditor Sign-Off Quote",
                min_aed=4_500.0,
                max_aed=8_500.0,
                fee_source_type="third_party_quoted_fee",
                notes="DMCC-approved third-party financial auditor annual engagement benchmark.",
            ),
        ),
        advantages=(
            "Highest Tier-1 UAE and correspondent banking recognition for trading & B2B operations",
            "Purpose-built commodities, metals, coffee/tea, and international trading desk ecosystem",
            "Supports multiple commercial/consulting activities under one FZCO umbrella",
        ),
        disadvantages=(
            "Mandatory annual audited financial statement filing increases ongoing compliance overhead",
            "Higher setup & renewal price floor than lean IFZA or DET Instant options",
        ),
    ),
    AuthorityProfile(
        option_code="DIFC",
        authority_code="DIFC",
        authority_name="Dubai International Financial Centre (DIFC)",
        jurisdiction_type="FreeZone",
        entity_structure="DIFC Innovation / Operating / Prescribed Holding Co",
        licence_type="DIFC Commercial / DFSA Innovation Testing Licence",
        official_url="https://www.difc.ae/business/starting-a-business",
        supported_activities=("fintech_platform", "holding", "saas", "consultancy"),
        unsupported_activities=("commodities", "physical_storefront", "warehouse", "trading"),
        eligible_office_types=("coworking", "serviced_office", "physical_lease"),
        office_requirement_summary="DIFC FinTech Hive / Gate Avenue coworking desk or regulated office suite.",
        supports_direct_uae_mainland_trade=False,
        supports_gov_tenders=False,
        supports_physical_storefront=False,
        supports_external_ministry_approvals=True,
        foreign_ownership_pct=100,
        base_visa_capacity=4,
        max_visa_capacity=100,
        expected_processing_days_min=14,
        expected_processing_days_max=45,
        banking_tier_strength=96,
        regulatory_simplicity_score=60,
        annual_audit_mandatory=True,
        tax_summary="0% QFZP Corporate Tax potential on qualifying financial/holding activities; DFSA prudential compliance required for regulated FinTech.",
        trading_restrictions="Common-law financial zone; regulated financial/payment services require explicit DFSA authorization before onboarding retail/UAE onshore funds.",
        fee_items=(
            FeeLineItem(
                item_name="DIFC Registrar Incorporation & Commercial/Innovation Fee",
                min_aed=28_000.0,
                max_aed=55_000.0,
                fee_source_type="official_authority_fee",
                notes="Innovation Licence / Prescribed Co vs full Operating Co schedule.",
            ),
            FeeLineItem(
                item_name="DIFC Desk / Registered Office & Visa Estimate",
                min_aed=12_000.0,
                max_aed=35_000.0,
                fee_source_type="internal_estimate",
                notes="Varies sharply between Innovation Hub subsidised desk and private Gate Village office.",
            ),
            FeeLineItem(
                item_name="Regulatory Compliance Officer / DFSA Application Advisory Quote",
                min_aed=15_000.0,
                max_aed=45_000.0,
                fee_source_type="third_party_quoted_fee",
                notes="Third-party FinTech compliance/audit advisor quote when DFSA authorization applies.",
            ),
        ),
        advantages=(
            "Independent English common-law DIFC Courts & gold-standard institutional VC cap-table readiness",
            "Direct access to DFSA Innovation Testing Licence and premier regional FinTech infrastructure",
            "Highest global Tier-1 & international private/correspondent banking comfort",
        ),
        disadvantages=(
            "Significantly higher licensing, legal, and compliance cost than DIC, IFZA, or DET",
            "Longer DFSA authorization timeline (4-12+ weeks for regulated financial activities)",
        ),
    ),
    AuthorityProfile(
        option_code="IFZA",
        authority_code="IFZA",
        authority_name="IFZA Dubai (International Free Zone Authority)",
        jurisdiction_type="FreeZone",
        entity_structure="Free Zone Limited Liability Company (FZCO)",
        licence_type="IFZA Professional / Commercial / Holding Licence",
        official_url="https://www.ifza.com/",
        supported_activities=(
            "consultancy",
            "saas",
            "services",
            "ecommerce",
            "holding",
            "trading",
            "other",
        ),
        unsupported_activities=(
            "fintech_platform",
            "physical_storefront",
            "warehouse",
            "commodities",
        ),
        eligible_office_types=("virtual_instant", "flexi_desk", "coworking", "serviced_office"),
        office_requirement_summary="Remote flexi-desk bundled cleanly at zero physical office overhead.",
        supports_direct_uae_mainland_trade=False,
        supports_gov_tenders=False,
        supports_physical_storefront=False,
        supports_external_ministry_approvals=False,
        foreign_ownership_pct=100,
        base_visa_capacity=0,
        max_visa_capacity=6,
        expected_processing_days_min=3,
        expected_processing_days_max=7,
        banking_tier_strength=74,
        regulatory_simplicity_score=93,
        annual_audit_mandatory=False,
        tax_summary="Potential 0% QFZP Corporate Tax on qualifying international B2B income if substance & rules satisfied; otherwise 9% above AED 375k.",
        trading_restrictions="International services/e-commerce/consultancy permitted; direct UAE onshore trade requires Mainland distributor or DET branch.",
        fee_items=(
            FeeLineItem(
                item_name="IFZA Base Licence Package (0-3 Visa Tiers)",
                min_aed=12_900.0,
                max_aed=21_900.0,
                fee_source_type="official_authority_fee",
                notes="Published IFZA zero-visa to multi-visa package tiers.",
            ),
            FeeLineItem(
                item_name="Establishment Card & Residency Visa Cost Estimate",
                min_aed=3_500.0,
                max_aed=9_500.0,
                fee_source_type="internal_estimate",
                notes="Scales per visa; 0-visa lean SPV/consulting setups pay lowest fees.",
            ),
        ),
        advantages=(
            "Most cost-efficient Dubai Free Zone entry for bootstrapped B2B founders & solo consultants",
            "Supports 0-visa digital/holding setups and remote digital incorporation",
            "Fast 3-7 business day issuance with minimal bureaucracy",
        ),
        disadvantages=(
            "Tier-1 UAE traditional banks scrutinize lean zero-office setups more strictly; digital banks work better initially",
            "Not suitable for physical commodities, warehousing, or >6 staff visa scaling",
        ),
    ),
    AuthorityProfile(
        option_code="DUBAI_COMMERCITY",
        authority_code="DUBAI_COMMERCITY",
        authority_name="Dubai CommerCity",
        jurisdiction_type="FreeZone",
        entity_structure="Dubai CommerCity Free Zone Company (FZCO)",
        licence_type="CommerCity E-Commerce & Regional Fulfillment Licence",
        official_url="https://www.dubaicommercity.ae/",
        supported_activities=("ecommerce", "marketplace", "trading", "saas"),
        unsupported_activities=("fintech_platform", "physical_storefront", "commodities"),
        eligible_office_types=("flexi_desk", "serviced_office", "warehouse"),
        office_requirement_summary="Smart Desk or dedicated regional logistics / fulfillment warehouse cluster.",
        supports_direct_uae_mainland_trade=False,
        supports_gov_tenders=False,
        supports_physical_storefront=False,
        supports_external_ministry_approvals=False,
        foreign_ownership_pct=100,
        base_visa_capacity=2,
        max_visa_capacity=50,
        expected_processing_days_min=5,
        expected_processing_days_max=10,
        banking_tier_strength=82,
        regulatory_simplicity_score=84,
        annual_audit_mandatory=False,
        tax_summary="Potential 0% QFZP on qualifying regional export / distribution via Free Zone warehouse; 5% VAT on UAE B2C supplies above threshold.",
        trading_restrictions="Optimized for cross-border GCC/MENA e-commerce; onshore UAE B2C last-mile requires customs clearance & onshore fulfillment partner or DET.",
        fee_items=(
            FeeLineItem(
                item_name="Dubai CommerCity Commercial / E-Commerce Licence Fee",
                min_aed=21_000.0,
                max_aed=32_000.0,
                fee_source_type="official_authority_fee",
                notes="Published CommerCity licensing & customs-linked cluster fee.",
            ),
            FeeLineItem(
                item_name="Smart Desk / Fulfillment Cluster Lease Estimate",
                min_aed=8_000.0,
                max_aed=28_000.0,
                fee_source_type="internal_estimate",
                notes="Depends on flexi smart desk vs bonded warehouse allocation.",
            ),
        ),
        advantages=(
            "Purpose-built e-commerce customs clearance, fulfillment, and regional MENA scaling",
            "Integrates warehouse + office + customs broker readiness cleanly",
        ),
        disadvantages=(
            "Pure brick-and-mortar Dubai retail storefront or UAE onshore D2C requires DET Mainland",
            "Narrower industry scope focused specifically on e-commerce & digital retail",
        ),
    ),
)
