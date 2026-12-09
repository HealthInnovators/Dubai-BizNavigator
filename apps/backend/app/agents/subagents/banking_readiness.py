"""Subagent 4: banking-readiness-agent — builds 17-section business plan, financials & KYB dossier."""

from __future__ import annotations

from typing import Any

from deepagents.middleware.subagents import SubAgent

from app.agents.contracts import (
    AgentContract,
    AgentExecutionLimits,
    AgentName,
    BankingReadinessInput,
    BankingReadinessPackage,
    MonthlyFinancialProjection,
)
from app.agents.controls import ExecutionControlConfig, execute_with_controls
from app.agents.vfs import make_agent_filesystem_permissions
from app.banking.business_plan import generate_17_section_business_plan
from app.banking.financial_engine import FinancialAssumptions, calculate_financial_projections
from app.banking.readiness_engine import BankingReadinessInputProfile, evaluate_banking_readiness

BANKING_READINESS_PROMPT = (
    "You are banking-readiness-agent, a UAE corporate banking KYB specialist. "
    "Generate bank-ready 17-section business plans, deterministic 12-month P&L/cash-flow projections "
    "distinguishing user inputs from AI assumptions, explainable KYB readiness scores (never represented "
    "as bank approval probability), and 13-category partner requirements. Never submit prior to HITL."
)


def _build_banking_package(payload: BankingReadinessInput) -> BankingReadinessPackage:
    profile = payload.startup_profile
    reg = payload.registration_payload
    has_resident = any(f.is_uae_resident for f in reg.founders_redacted)
    pathway = "FreeZone" if "FZ" in reg.entity_legal_form else "Mainland_DET"
    partner_code = "emirates_nbd" if profile.preferred_bank_tier == "tier1_uae" else "wio_business"

    r_prof = BankingReadinessInputProfile(
        partner_code=partner_code,
        jurisdiction_pathway=pathway,
        target_authority=reg.target_authority,
        licence_category=reg.licence_category,
        business_sector=profile.industry_sector,
        is_uae_resident_founder=has_resident,
        founder_kyc_verified=False,
        incorporation_docs_ready=False,
        moa_and_share_register_ready=bool(reg.shareholders),
        ubo_declaration_verified=reg.ubo_declaration_required,
        proof_of_address_available=False,
        source_of_funds_documented=False,
        source_of_wealth_documented=False,
        business_model_clear=bool(profile.business_description or profile.industry_sector),
        expected_monthly_volume_aed=max(20_000.0, profile.capital_aed * 0.4),
        expected_counterparties=["Regional GCC / Global Enterprise B2B Counterparties"],
        financial_projections_complete=True,
        compliance_checklist_ready=bool(payload.regulatory_research.citations),
        capital_aed=profile.capital_aed,
    )
    readiness = evaluate_banking_readiness(r_prof)

    assumptions = FinancialAssumptions(
        initial_capital_aed=float(profile.capital_aed),
        month_1_revenue_aed=max(15_000.0, profile.capital_aed * 0.25),
        monthly_payroll_aed=max(10_000.0, 6_000.0 + profile.visa_quota_needed * 3_500.0),
        staff_headcount=max(1, profile.visa_quota_needed),
        assumption_sources={
            "initial_capital_aed": "user_provided",
            "month_1_revenue_aed": "ai_assumed",
            "monthly_revenue_growth_rate": "ai_assumed",
            "cogs_pct_of_revenue": "ai_assumed",
            "monthly_payroll_aed": "ai_assumed",
            "monthly_rent_aed": "ai_assumed",
            "annual_licensing_expense_aed": "ai_assumed",
            "monthly_other_opex_aed": "ai_assumed",
            "ar_days": "ai_assumed",
            "ap_days": "ai_assumed",
        },
    )
    fin_model = calculate_financial_projections(assumptions)

    plan = generate_17_section_business_plan(
        company_name=profile.company_name,
        industry_sector=profile.industry_sector,
        business_description=profile.business_description,
        entity_legal_form=reg.entity_legal_form,
        target_authority=reg.target_authority,
        jurisdiction_pathway=pathway,
        trade_name=reg.trade_name_candidates[0],
        founders_summary=[
            f"{f.full_name} ({f.nationality}, {f.ownership_percentage}%)"
            for f in reg.founders_redacted
        ],
        activity_titles=[a.title for a in reg.activity_codes],
        expected_counterparties=r_prof.expected_counterparties,
        recommended_banks=readiness.recommended_partners,
        financials=fin_model,
    )

    projections_contract = [
        MonthlyFinancialProjection(
            month=r.month,
            projected_revenue_aed=r.revenue_aed,
            operating_expense_aed=r.total_operating_expenses_aed,
            net_cashflow_aed=r.net_cash_flow_aed,
        )
        for r in fin_model.monthly
    ]

    cit_links = "\n".join(
        f"- [{c.authority}]({c.url}) — {c.summary}"
        for c in payload.regulatory_research.citations[:5]
    )
    checklist_md = (
        f"# UAE Regulatory & Banking Compliance Checklist — {profile.company_name}\n\n"
        "## Corporate Tax, VAT & UBO Obligations\n"
        f"- {payload.regulatory_research.corporate_tax_summary}\n"
        f"- {payload.regulatory_research.vat_summary}\n"
        + "\n".join(f"- {o}" for o in payload.regulatory_research.ubo_and_aml_obligations)
        + "\n\n## Special Regulatory Approvals\n"
        + "\n".join(f"- {a}" for a in payload.regulatory_research.special_approvals_required)
        + "\n\n## Corporate Bank KYC/KYB Package Requirements\n"
        + "\n".join(f"- [ ] [{r.category}] {r.description}" for r in readiness.requirements)
        + "\n\n## Official Regulatory References\n"
        f"{cit_links}\n"
    )

    source_of_funds = [
        f"Founder equity injection (AED {profile.capital_aed:,.0f}) — 6 months stamped origin bank statements",
        "Board/Shareholder Capital Resolution upon Trade Licence issuance",
    ]
    bank_labels = [p.replace("_", " ").title() for p in readiness.recommended_partners]

    return BankingReadinessPackage(
        recommended_banks=bank_labels,
        kyc_kyb_checklist=[r.description for r in readiness.requirements],
        source_of_funds_requirements=source_of_funds,
        missing_banking_documents=readiness.missing_items,
        readiness_score=readiness.readiness_score,
        business_plan_markdown=plan.markdown,
        compliance_checklist_markdown=checklist_md,
        financial_projections_12m=projections_contract,
        hitl_approved=False,
        is_sample_projection=True,
    )


async def execute_banking_readiness(
    payload: BankingReadinessInput,
    *,
    controls: ExecutionControlConfig,
) -> BankingReadinessPackage:
    """Execute `banking-readiness-agent` producing 17-section dossier & deterministic financials."""

    async def _run() -> BankingReadinessPackage:
        return _build_banking_package(payload)

    return await execute_with_controls(
        _run,
        timeout_seconds=controls.tool_timeout_seconds,
        max_retries=controls.max_retries,
        backoff_seconds=controls.retry_backoff_seconds,
        operation_name=AgentName.BANKING_READINESS_AGENT.value,
    )


def get_banking_readiness_contract() -> AgentContract:
    """Return governance contract for `banking-readiness-agent`."""
    return AgentContract(
        name=AgentName.BANKING_READINESS_AGENT,
        description="Evaluates UAE bank KYB readiness and drafts 17-section business plans & projections.",
        input_schema="BankingReadinessInput",
        output_schema="BankingReadinessPackage",
        allowed_tools=["prepare_banking_readiness_check", "read_file", "write_file"],
        denied_tools=["submit_banking_package"],
        read_only_vfs=False,
        limits=AgentExecutionLimits(max_tool_calls=6, timeout_seconds=30.0, max_retries=2),
    )


def build_banking_readiness_subagent(tools: list[Any]) -> SubAgent:
    """Build DeepAgents SubAgent descriptor for `banking-readiness-agent`."""
    return {
        "name": AgentName.BANKING_READINESS_AGENT.value,
        "description": (
            "Generates UAE corporate bank 13-category KYC/KYB readiness assessments, 17-section business plans, "
            "and mathematically consistent 12-month financial projections."
        ),
        "system_prompt": BANKING_READINESS_PROMPT,
        "tools": tools,
        "permissions": make_agent_filesystem_permissions(read_only=False),
        "response_format": BankingReadinessPackage,
    }
