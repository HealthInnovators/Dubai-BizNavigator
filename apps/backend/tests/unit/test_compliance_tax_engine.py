"""Unit tests for Phase 12 UAE Tax, VAT, Corporate Tax QFZP, ESR, Calendar & Change Rules."""

from __future__ import annotations

from datetime import date

from app.compliance.assessment_engine import (
    ComplianceAssessmentProfile,
    evaluate_compliance_obligations,
)
from app.compliance.calendar import generate_workspace_compliance_calendar
from app.compliance.change_management import evaluate_regulatory_change_impact
from app.compliance.rules import ComplianceRuleConfig, VATThresholdConfig


def test_vat_configurable_thresholds_and_corporate_tax_non_automatic_qfzp() -> None:
    """VAT handles 375k/187.5k cleanly; Free Zone without substance/audit never gets 0% CT automatically."""
    # Free Zone company earning AED 600k taxable income WITHOUT substance/audit -> 9% CT + Mandatory VAT!
    fz_unverified = ComplianceAssessmentProfile(
        legal_structure="FreeZone FZ-LLC",
        jurisdiction="DIC",
        business_activities=["Enterprise B2B SaaS"],
        expected_annual_revenue_aed=900_000.0,
        estimated_taxable_income_aed=600_000.0,
        physical_uae_premises=False,
        has_qualifying_freezone_substance=False,
        has_audited_financial_statements=False,
        employee_count=1,
        incorporation_date=date(2025, 1, 15),
    )
    rep_9pct = evaluate_compliance_obligations(fz_unverified)
    assert rep_9pct.corporate_tax.tax_registration_required is True
    assert rep_9pct.corporate_tax.qfzp_eligible is False
    assert rep_9pct.corporate_tax.applicable_tax_rate == 0.09
    assert len(rep_9pct.corporate_tax.qfzp_failed_conditions) >= 2
    assert rep_9pct.vat.status == "MANDATORY_REGISTRATION"
    assert rep_9pct.vat.mandatory_threshold_aed == 375_000.0
    assert rep_9pct.esr.status == "historical_scope_not_triggered"  # Post-2022 entity

    # Free Zone company WITH full verified substance, audit, premises & de-minimis -> 0% QFZP
    fz_qualified = fz_unverified.model_copy(
        update={
            "physical_uae_premises": True,
            "has_qualifying_freezone_substance": True,
            "has_audited_financial_statements": True,
            "expected_annual_revenue_aed": 250_000.0,  # Voluntary VAT tier (187.5k - 375k)
        }
    )
    rep_0pct = evaluate_compliance_obligations(fz_qualified)
    assert rep_0pct.corporate_tax.qfzp_eligible is True
    assert rep_0pct.corporate_tax.applicable_tax_rate == 0.0
    assert rep_0pct.vat.status == "VOLUNTARY_ELIGIBLE"

    # Configurable threshold test + below threshold + DNFBP AML goAML detection
    dnfbp_low = ComplianceAssessmentProfile(
        legal_structure="FreeZone FZCO",
        jurisdiction="DMCC",
        business_activities=["Physical Gold & Precious Metals Trading"],
        expected_annual_revenue_aed=120_000.0,
        estimated_taxable_income_aed=40_000.0,
        employee_count=2,
        incorporation_date=date(2025, 3, 1),
    )
    custom_rules = ComplianceRuleConfig(
        vat=VATThresholdConfig(mandatory_threshold_aed=400_000.0, voluntary_threshold_aed=200_000.0)
    )
    rep_dnfbp = evaluate_compliance_obligations(dnfbp_low, rules=custom_rules)
    assert rep_dnfbp.vat.status == "BELOW_THRESHOLD_MONITOR"
    assert rep_dnfbp.vat.mandatory_threshold_aed == 400_000.0
    assert rep_dnfbp.aml_kyc.status == "mandatory"
    assert any("goAML" in r for r in rep_dnfbp.aml_kyc.requirements)


def test_compliance_calendar_and_7_step_regulatory_change_impact() -> None:
    """Calendar stores authority/evidence/reminders; change impact filters profiles & keeps history."""
    profile = ComplianceAssessmentProfile(
        legal_structure="Mainland LLC",
        jurisdiction="DET",
        business_activities=["E-Commerce"],
        expected_annual_revenue_aed=500_000.0,
        incorporation_date=date(2026, 1, 10),
        financial_year_end=date(2026, 12, 31),
    )
    report = evaluate_compliance_obligations(profile)
    cal = generate_workspace_compliance_calendar(report, reference_date=date(2026, 1, 15))
    assert len(cal) >= 5
    codes = {c.code for c in cal}
    assert {
        "UBO_INITIAL_FILING",
        "CT_REGISTRATION",
        "CT_ANNUAL_RETURN",
        "VAT_COMPLIANCE_CHECK",
    }.issubset(codes)
    assert all(c.responsible_party and c.applicable_authority and c.evidence_source for c in cal)
    assert all(c.reminder_schedule for c in cal)

    impact = evaluate_regulatory_change_impact(
        authority="UAE Federal Tax Authority",
        title="FTA Decision on QFZP De-Minimis Documentation",
        change_summary="Updated Corporate Tax QFZP documentation deadline notice.",
        source_url="https://tax.gov.ae/en/taxes/corporate.tax",
        effective_date=date(2026, 6, 1),
        candidate_workspaces=[
            ("ws-det", profile),
            (
                "ws-dic",
                ComplianceAssessmentProfile(
                    legal_structure="FreeZone FZ-LLC",
                    jurisdiction="DIC",
                    expected_annual_revenue_aed=800_000.0,
                ),
            ),
        ],
    )
    assert "corporate_tax" in impact.affected_regulations
    assert len(impact.affected_workspace_ids) == 2
    assert impact.potential_consequences
    assert impact.preserves_prior_assessments is True
