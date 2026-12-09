"""Structured Phase 9 business intake schemas with draft save/resume completeness calculation."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.agents.contracts import FounderInput, StartupProfileInput


class ShareholderEntry(BaseModel):
    """PII-safe shareholder/cap-table entry."""

    holder_name: str = Field(..., min_length=1, max_length=200)
    holder_type: Literal["individual", "corporate"] = "individual"
    ownership_percentage: float = Field(..., gt=0.0, le=100.0)
    nationality: str = Field(default="International", max_length=100)


class BankingRequirementsInput(BaseModel):
    """Founder banking posture & payment corridor requirements."""

    preferred_bank_tier: Literal["digital", "tier1_uae", "international"] = "digital"
    multi_currency_needed: bool = True
    international_wires: bool = True
    high_volume_fx: bool = False
    corporate_cards_needed: bool = False
    merchant_acquiring_needed: bool = False


class BusinessIntakeProfile(BaseModel):
    """Full 18-field Phase 9 structured intake allowing incomplete draft save/resume."""

    proposed_company_name: str = Field(default="", max_length=200)
    industry_sector: str = Field(default="", max_length=120)
    business_description: str = Field(default="", max_length=3000)
    business_activity: str = Field(default="", max_length=255)
    additional_activities: list[str] = Field(default_factory=list)
    revenue_model: Literal["B2B", "B2C", "B2G", "B2B2C", "hybrid", ""] = ""
    saas_or_marketplace_model: Literal[
        "saas",
        "marketplace",
        "services",
        "trading",
        "commodities",
        "fintech_platform",
        "ecommerce",
        "consultancy",
        "holding",
        "other",
        "",
    ] = ""
    target_customers: list[str] = Field(default_factory=list)
    uae_local_market_required: bool = False
    international_trading_required: bool = True
    expected_annual_revenue_aed: float | None = Field(default=None, ge=0.0)
    number_of_founders: int | None = Field(default=None, ge=1, le=50)
    shareholding_structure: list[ShareholderEntry] = Field(default_factory=list)
    number_of_employees: int | None = Field(default=None, ge=0, le=10_000)
    visa_requirements: int = Field(default=1, ge=0, le=500)
    office_requirements: Literal[
        "virtual_instant",
        "flexi_desk",
        "coworking",
        "serviced_office",
        "physical_lease",
        "warehouse",
    ] = "flexi_desk"
    available_capital_aed: float | None = Field(default=None, ge=0.0)
    preferred_setup_budget_aed: float | None = Field(default=None, ge=0.0)
    banking_requirements: BankingRequirementsInput = Field(default_factory=BankingRequirementsInput)
    last_saved_step: str = Field(default="intake", max_length=64)
    requires_external_regulatory_approval: bool = False
    requires_gov_tenders: bool = False
    physical_storefront_required: bool = False

    def compute_completion(self) -> tuple[bool, int, list[str]]:
        """Evaluate intake completeness cleanly across required planning dimensions."""
        required_checks: list[tuple[str, bool]] = [
            ("proposed_company_name", bool(self.proposed_company_name.strip())),
            ("industry_sector", bool(self.industry_sector.strip())),
            ("business_description", bool(self.business_description.strip())),
            ("business_activity", bool(self.business_activity.strip())),
            ("revenue_model", bool(self.revenue_model.strip())),
            ("saas_or_marketplace_model", bool(self.saas_or_marketplace_model.strip())),
            ("target_customers", bool(self.target_customers)),
            ("expected_annual_revenue_aed", self.expected_annual_revenue_aed is not None),
            ("number_of_founders", self.number_of_founders is not None),
            ("shareholding_structure", bool(self.shareholding_structure)),
            ("number_of_employees", self.number_of_employees is not None),
            ("available_capital_aed", self.available_capital_aed is not None),
            ("preferred_setup_budget_aed", self.preferred_setup_budget_aed is not None),
        ]
        missing = [field for field, ok in required_checks if not ok]
        pct = round(((len(required_checks) - len(missing)) / len(required_checks)) * 100)
        return len(missing) == 0, pct, missing

    def to_startup_profile_input(self) -> StartupProfileInput:
        """Convert rich Phase 9 intake into canonical multi-agent `StartupProfileInput`."""
        office_map: dict[
            str, Literal["flexi_desk", "coworking", "serviced_office", "physical_lease"]
        ] = {
            "virtual_instant": "flexi_desk",
            "flexi_desk": "flexi_desk",
            "coworking": "coworking",
            "serviced_office": "serviced_office",
            "physical_lease": "physical_lease",
            "warehouse": "physical_lease",
        }
        founders: list[FounderInput] = [
            FounderInput(
                full_name=s.holder_name,
                nationality=s.nationality,
                ownership_percentage=s.ownership_percentage,
                role_title="Founder / Shareholder",
            )
            for s in self.shareholding_structure
        ]
        rev_parts = [p for p in (self.revenue_model, self.saas_or_marketplace_model) if p]
        _, _, missing = self.compute_completion()
        return StartupProfileInput(
            company_name=(self.proposed_company_name or "Draft UAE Venture").strip(),
            industry_sector=(self.industry_sector or self.business_activity or "B2B SaaS").strip(),
            revenue_model=" ".join(rev_parts) or "B2B SaaS",
            uae_local_trade=self.uae_local_market_required
            or self.requires_gov_tenders
            or self.physical_storefront_required,
            visa_quota_needed=self.visa_requirements,
            office_preference=office_map.get(self.office_requirements, "flexi_desk"),
            capital_aed=float(
                self.available_capital_aed
                if self.available_capital_aed is not None
                else (self.preferred_setup_budget_aed or 50_000.0)
            ),
            business_description=self.business_description or self.business_activity,
            founders=founders,
            preferred_bank_tier=self.banking_requirements.preferred_bank_tier,
            missing_fields=missing,
        )

    @classmethod
    def from_startup_profile_input(cls, profile: StartupProfileInput) -> BusinessIntakeProfile:
        """Reconstruct a full `BusinessIntakeProfile` cleanly from agent `StartupProfileInput`."""
        sec_rev = f"{profile.industry_sector} {profile.revenue_model} {profile.business_description}".lower()
        rev_model: Literal["B2B", "B2C", "B2G", "B2B2C", "hybrid", ""] = "B2B"
        if "b2g" in sec_rev or "government" in sec_rev:
            rev_model = "B2G"
        elif "b2c" in sec_rev or "retail" in sec_rev or "d2c" in sec_rev:
            rev_model = "B2C"
        elif "marketplace" in sec_rev or "b2b2c" in sec_rev:
            rev_model = "B2B2C"

        biz_model: Literal[
            "saas",
            "marketplace",
            "services",
            "trading",
            "commodities",
            "fintech_platform",
            "ecommerce",
            "consultancy",
            "holding",
            "other",
            "",
        ] = "saas"
        if any(k in sec_rev for k in ("fintech", "payment", "banking", "wealth")):
            biz_model = "fintech_platform"
        elif any(k in sec_rev for k in ("commodit", "gold", "metals", "oil", "grain")):
            biz_model = "commodities"
        elif any(
            k in sec_rev for k in ("ecommerce", "e-commerce", "online store", "d2c", "retail")
        ):
            biz_model = "ecommerce"
        elif "marketplace" in sec_rev:
            biz_model = "marketplace"
        elif any(k in sec_rev for k in ("consult", "advisory", "agency")):
            biz_model = "consultancy"
        elif any(k in sec_rev for k in ("holding", "spv")):
            biz_model = "holding"
        elif any(k in sec_rev for k in ("trading", "import", "export", "wholesale")):
            biz_model = "trading"

        shareholding = [
            ShareholderEntry(
                holder_name=f.full_name,
                ownership_percentage=f.ownership_percentage,
                nationality=f.nationality,
            )
            for f in profile.founders
        ] or [ShareholderEntry(holder_name="Lead Founder", ownership_percentage=100.0)]

        return cls(
            proposed_company_name=profile.company_name,
            industry_sector=profile.industry_sector,
            business_description=profile.business_description or profile.industry_sector,
            business_activity=profile.industry_sector,
            revenue_model=rev_model,
            saas_or_marketplace_model=biz_model,
            target_customers=["UAE Clients"] if profile.uae_local_trade else ["Global Clients"],
            uae_local_market_required=profile.uae_local_trade,
            international_trading_required=not profile.uae_local_trade
            or any(k in sec_rev for k in ("saas", "export", "global", "marketplace")),
            expected_annual_revenue_aed=max(300_000.0, profile.capital_aed * 4.0),
            number_of_founders=len(shareholding),
            shareholding_structure=shareholding,
            number_of_employees=max(1, profile.visa_quota_needed),
            visa_requirements=profile.visa_quota_needed,
            office_requirements=profile.office_preference,
            available_capital_aed=profile.capital_aed,
            preferred_setup_budget_aed=max(20_000.0, min(80_000.0, profile.capital_aed)),
            banking_requirements=BankingRequirementsInput(
                preferred_bank_tier=profile.preferred_bank_tier
            ),
            requires_gov_tenders=("government" in sec_rev or "b2g" in sec_rev),
            physical_storefront_required=any(
                k in sec_rev for k in ("storefront", "restaurant", "clinic", "salon", "shop")
            ),
        )
