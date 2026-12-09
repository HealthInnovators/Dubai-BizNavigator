"""Unit tests for Phase 11 Banking Adapters, Financials, 17-Section Business Plan & Readiness."""

from __future__ import annotations

import io
import uuid

import pytest
from pypdf import PdfReader

from app.banking.adapters import BANKING_ADAPTER_REGISTRY, get_banking_adapter
from app.banking.business_plan import (
    REQUIRED_17_SECTIONS,
    generate_17_section_business_plan,
    render_business_plan_pdf_bytes,
)
from app.banking.financial_engine import (
    FinancialAssumptions,
    calculate_financial_projections,
    verify_mathematical_consistency,
)
from app.banking.readiness_engine import BankingReadinessInputProfile, evaluate_banking_readiness
from app.core.config import Environment, Settings
from app.core.exceptions import AuthorizationError


def test_financial_engine_determinism_attribution_and_edits() -> None:
    """Financial model calculates 9 lines consistently, tracks sources, and recalculates edits."""
    base = FinancialAssumptions(
        initial_capital_aed=120_000.0,
        month_1_revenue_aed=25_000.0,
        monthly_revenue_growth_rate=0.08,
        cogs_pct_of_revenue=0.20,
        monthly_payroll_aed=10_000.0,
        monthly_rent_aed=2_000.0,
        annual_licensing_expense_aed=24_000.0,
        monthly_other_opex_aed=3_000.0,
    )
    model1 = calculate_financial_projections(base)
    assert len(model1.monthly) == 12
    ok1, notes1 = verify_mathematical_consistency(model1)
    assert ok1 is True, notes1
    assert model1.annual_licensing_expenses_aed == 24_000.0
    assert model1.assumptions.assumption_sources["month_1_revenue_aed"] == "ai_assumed"

    # Founder edits revenue and payroll -> source flips strictly to `user_provided` & totals update
    edited = base.with_user_edits(
        {"month_1_revenue_aed": 45_000.0, "monthly_payroll_aed": 18_000.0}
    )
    assert edited.assumption_sources["month_1_revenue_aed"] == "user_provided"
    assert edited.assumption_sources["monthly_payroll_aed"] == "user_provided"
    assert edited.assumption_sources["monthly_rent_aed"] == "ai_assumed"

    model2 = calculate_financial_projections(edited)
    ok2, notes2 = verify_mathematical_consistency(model2)
    assert ok2 is True, notes2
    assert model2.annual_revenue_aed > model1.annual_revenue_aed
    assert model2.annual_payroll_aed == 18_000.0 * 12


def test_readiness_13_requirements_non_probability_and_17_section_pdf() -> None:
    """Readiness checks 8 dimensions & 13 partner requirements; PDF exports all 17 plan sections."""
    # Verify all 4 partner adapters return honest sandbox/mock capabilities & 13 requirement categories
    for code in BANKING_ADAPTER_REGISTRY:
        adapter = get_banking_adapter(code)
        caps = adapter.capability_metadata()
        assert caps["is_sandbox"] is True
        assert caps["production_bank_api_available"] is False
        assert caps["automated_transactions_blocked"] is True
        reqs = adapter.get_requirements(
            jurisdiction_pathway="Mainland_DET",
            licence_category="Technology",
            is_uae_resident_founder=True,
            high_capital_or_regulated=True,
        )
        cats = {r.category for r in reqs}
        assert len(cats) == 13

    profile = BankingReadinessInputProfile(
        partner_code="wio_business",
        jurisdiction_pathway="FreeZone",
        target_authority="DIC",
        business_sector="B2B SaaS",
        is_uae_resident_founder=True,
        founder_kyc_verified=True,
        incorporation_docs_ready=False,
        moa_and_share_register_ready=True,
        ubo_declaration_verified=True,
        proof_of_address_available=True,
        source_of_funds_documented=True,
        expected_counterparties=["Enterprise GCC B2B Clients"],
    )
    report = evaluate_banking_readiness(profile)
    assert len(report.dimensions) == 8
    assert report.is_bank_approval_probability is False
    assert "NOT represent a bank approval probability" in report.score_methodology_disclaimer
    assert any("Trade Licence" in m for m in report.missing_items)

    fin = calculate_financial_projections(FinancialAssumptions())
    plan = generate_17_section_business_plan(
        company_name="DesertPulse AI FZ-LLC",
        industry_sector="B2B SaaS",
        business_description="Enterprise AI analytics software.",
        entity_legal_form="DIC FZ-LLC",
        target_authority="DIC",
        jurisdiction_pathway="FreeZone",
        trade_name="DesertPulse AI",
        founders_summary=["Nadia Founder (UK, 100%)"],
        activity_titles=["Computer Programming Activities"],
        expected_counterparties=["GCC Enterprise Clients"],
        recommended_banks=["Wio Business"],
        financials=fin,
    )
    assert set(REQUIRED_17_SECTIONS).issubset(set(plan.sections.keys()))
    pdf_bytes = render_business_plan_pdf_bytes(plan)
    reader = PdfReader(io.BytesIO(pdf_bytes))
    assert len(reader.pages) >= 1
    full_pdf_text = "\n".join(p.extract_text() or "" for p in reader.pages)
    assert "1. Executive Summary" in full_pdf_text
    assert "17. Compliance Framework" in full_pdf_text


async def test_banking_adapter_blocks_unapproved_and_transactions() -> None:
    """Sandbox adapter fails closed on missing HITL, unapproved integration & transactions."""
    adapter = get_banking_adapter("wio_business")
    settings = Settings(ENVIRONMENT=Environment.TESTING)
    pkg_id = uuid.uuid4()

    with pytest.raises(AuthorizationError, match="HITL_APPROVAL_REQUIRED"):
        await adapter.submit_sandbox_application(
            package_id=pkg_id,
            hitl_approved=False,
            approved_partner_integration=True,
            initiate_transaction=False,
            settings=settings,
            payload_summary_redacted={},
        )

    with pytest.raises(AuthorizationError, match="PARTNER_INTEGRATION_UNAPPROVED"):
        await adapter.submit_sandbox_application(
            package_id=pkg_id,
            hitl_approved=True,
            approved_partner_integration=False,
            initiate_transaction=False,
            settings=settings,
            payload_summary_redacted={},
        )

    with pytest.raises(AuthorizationError, match="AUTOMATED_TRANSACTION_PROHIBITED"):
        await adapter.submit_sandbox_application(
            package_id=pkg_id,
            hitl_approved=True,
            approved_partner_integration=True,
            initiate_transaction=True,
            settings=settings,
            payload_summary_redacted={},
        )
