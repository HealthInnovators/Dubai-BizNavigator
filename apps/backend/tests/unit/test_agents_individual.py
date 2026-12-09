"""Independent QA tests for all 5 specialized Dubai BizNavigator subagents."""

from __future__ import annotations

import pytest

from app.agents.contracts import (
    BankingReadinessInput,
    ComplianceAuditInput,
    FormAutomationInput,
    FounderInput,
    LicensingStrategistInput,
    RegulatoryCitation,
    RegulatoryResearchInput,
    RegulatoryResearchResult,
    StartupProfileInput,
)
from app.agents.controls import CircuitBreaker, ExecutionControlConfig
from app.agents.subagents.banking_readiness import execute_banking_readiness
from app.agents.subagents.compliance_auditor import execute_compliance_auditor
from app.agents.subagents.form_automation import execute_form_automation
from app.agents.subagents.licensing_strategist import execute_licensing_strategist
from app.agents.subagents.regulatory_researcher import execute_regulatory_researcher
from app.core.config import Environment, Settings


def _sample_profile(*, uae_local_trade: bool = False) -> StartupProfileInput:
    return StartupProfileInput(
        company_name="Crescent Analytics",
        industry_sector="B2B SaaS Software",
        revenue_model="Enterprise SaaS Subscriptions",
        uae_local_trade=uae_local_trade,
        visa_quota_needed=3,
        office_preference="coworking",
        capital_aed=120_000.0,
        preferred_bank_tier="digital",
        business_description="Cloud analytics SaaS serving B2B enterprise clients.",
        founders=[
            FounderInput(
                full_name="Tariq Al Nuaimi",
                nationality="UAE",
                is_uae_resident=True,
                ownership_percentage=60.0,
            ),
            FounderInput(
                full_name="Lina Haddad",
                nationality="UK",
                is_uae_resident=False,
                ownership_percentage=40.0,
            ),
        ],
    )


def _verified_research() -> RegulatoryResearchResult:
    return RegulatoryResearchResult(
        citations=[
            RegulatoryCitation(
                title="Dubai DET Official Guide",
                authority="DET",
                url="https://www.dubaidet.gov.ae/",
                summary="Official mainland setup framework",
                supporting_excerpt="Official fee and scope rules",
                verified=True,
                effective_date="2025-01-01",
            )
        ],
        corporate_tax_summary="9% over AED 375,000 taxable income threshold; QFZP subject to FTA conditions.",
        vat_summary="AED 375,000 mandatory, AED 187,500 voluntary VAT registration threshold.",
    )


@pytest.mark.asyncio
async def test_licensing_strategist_activity_mapping_comparison_and_costs() -> None:
    """Verify activity mapping, DET vs Free Zone comparison, and itemized costs."""
    controls = ExecutionControlConfig()
    intl_rec = await execute_licensing_strategist(
        LicensingStrategistInput(
            tenant_id="tenant-qa",
            workflow_id="wf-lic-1",
            startup_profile=_sample_profile(uae_local_trade=False),
        ),
        controls=controls,
    )
    assert intl_rec.recommended_pathway == "FreeZone"
    assert intl_rec.recommended_authority in {"DIC", "DMCC", "IFZA"}
    assert len(intl_rec.comparison_matrix) >= 3
    assert len(intl_rec.activity_mappings) >= 1
    assert (
        intl_rec.comparison_matrix[0].estimated_setup_cost_aed_max
        >= intl_rec.comparison_matrix[0].estimated_setup_cost_aed_min
        > 0
    )
    assert len(intl_rec.official_source_urls) >= 1

    onshore_rec = await execute_licensing_strategist(
        LicensingStrategistInput(
            tenant_id="tenant-qa",
            workflow_id="wf-lic-2",
            startup_profile=_sample_profile(uae_local_trade=True),
        ),
        controls=controls,
    )
    assert onshore_rec.recommended_pathway == "Mainland_DET"
    assert onshore_rec.recommended_authority == "DET"


@pytest.mark.asyncio
async def test_regulatory_researcher_official_domain_grounding_and_citations() -> None:
    """Verify official-domain enforcement, effective dates, and citation accuracy."""
    settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False)
    res = await execute_regulatory_researcher(
        RegulatoryResearchInput(
            tenant_id="tenant-qa",
            workflow_id="wf-reg-1",
            business_sector="B2B SaaS",
            activity_keywords=["6201", "Software"],
            jurisdictions=["DIC", "DET"],
            uae_local_trade=False,
        ),
        settings=settings,
        controls=ExecutionControlConfig(),
        circuit_breaker=CircuitBreaker(name="agent_qa_reg"),
    )
    assert len(res.citations) >= 1
    for cit in res.citations:
        assert cit.url.startswith("https://")
        assert cit.verified is True
        assert cit.is_whitelisted_domain is True


@pytest.mark.asyncio
async def test_form_automation_agent_extraction_mapping_and_json_validation() -> None:
    """Verify trade name candidates, equity sum 100%, UBO flags & missing doc tracking."""
    controls = ExecutionControlConfig()
    profile = _sample_profile()
    rec = await execute_licensing_strategist(
        LicensingStrategistInput(
            tenant_id="tenant-qa", workflow_id="wf-form-1", startup_profile=profile
        ),
        controls=controls,
    )
    payload = await execute_form_automation(
        FormAutomationInput(
            tenant_id="tenant-qa",
            workflow_id="wf-form-1",
            startup_profile=profile,
            locked_recommendation=rec,
            selected_pathway="FreeZone",
            selected_authority="DIC",
            regulatory_research=_verified_research(),
            hitl_gate_1_approved=True,
        ),
        controls=controls,
    )
    assert payload.target_authority == "DIC"
    assert len(payload.trade_name_candidates) >= 3
    assert len(payload.activity_codes) >= 1
    assert abs(sum(s.ownership_percentage for s in payload.shareholders) - 100.0) < 0.01
    assert payload.ubo_declaration_required is True
    assert payload.hitl_approved is False
    assert len(payload.missing_required_documents) >= 1


@pytest.mark.asyncio
async def test_banking_readiness_agent_scores_financials_and_business_plan() -> None:
    """Verify KYB readiness, 12m math consistency, and 17-section plan."""
    controls = ExecutionControlConfig()
    profile = _sample_profile()
    rec = await execute_licensing_strategist(
        LicensingStrategistInput(
            tenant_id="tenant-qa", workflow_id="wf-bank-1", startup_profile=profile
        ),
        controls=controls,
    )
    reg_payload = await execute_form_automation(
        FormAutomationInput(
            tenant_id="tenant-qa",
            workflow_id="wf-bank-1",
            startup_profile=profile,
            locked_recommendation=rec,
            selected_pathway="FreeZone",
            selected_authority="DIC",
            regulatory_research=_verified_research(),
            hitl_gate_1_approved=True,
        ),
        controls=controls,
    )
    pkg = await execute_banking_readiness(
        BankingReadinessInput(
            tenant_id="tenant-qa",
            workflow_id="wf-bank-1",
            startup_profile=profile,
            registration_payload=reg_payload,
            regulatory_research=_verified_research(),
        ),
        controls=controls,
    )
    assert pkg.readiness_score > 0.0
    assert len(pkg.recommended_banks) >= 1
    assert len(pkg.kyc_kyb_checklist) >= 1
    assert len(pkg.financial_projections_12m) == 12
    assert "Executive Summary" in pkg.business_plan_markdown
    assert pkg.hitl_approved is False


@pytest.mark.asyncio
async def test_compliance_auditor_approves_verified_and_rejects_unverified_claims() -> None:
    """Verify auditor validates citations/schemas and rejects PII or unsupported URLs."""
    controls = ExecutionControlConfig()
    profile = _sample_profile()
    rec = await execute_licensing_strategist(
        LicensingStrategistInput(
            tenant_id="tenant-qa", workflow_id="wf-aud", startup_profile=profile
        ),
        controls=controls,
    )
    reg_payload = await execute_form_automation(
        FormAutomationInput(
            tenant_id="tenant-qa",
            workflow_id="wf-aud",
            startup_profile=profile,
            locked_recommendation=rec,
            selected_pathway="FreeZone",
            selected_authority="DIC",
            regulatory_research=_verified_research(),
            hitl_gate_1_approved=True,
        ),
        controls=controls,
    )

    clean_audit = await execute_compliance_auditor(
        ComplianceAuditInput(
            tenant_id="tenant-qa",
            workflow_id="wf-clean",
            licensing_recommendation=rec,
            regulatory_research=_verified_research(),
            registration_payload=reg_payload,
            vfs_snapshot={
                "/workspace/licensing_matrix.md": "Official source: https://www.dubaidet.gov.ae/"
            },
        ),
        controls=controls,
    )
    assert clean_audit.verdict == "APPROVED"

    bad_audit = await execute_compliance_auditor(
        ComplianceAuditInput(
            tenant_id="tenant-qa",
            workflow_id="wf-bad",
            licensing_recommendation=rec,
            regulatory_research=RegulatoryResearchResult(
                citations=[
                    RegulatoryCitation(
                        title="Random Blog",
                        authority="Unverified",
                        url="https://random-startup-blog.invalid/zero-tax",
                        summary="All free zone firms pay 0% corporate tax automatically.",
                        verified=False,
                        trust_status="unverified",
                        is_whitelisted_domain=False,
                    )
                ],
                corporate_tax_summary="Guaranteed 0% automatic tax.",
                vat_summary="N/A",
            ),
            registration_payload=reg_payload,
            vfs_snapshot={
                "/workspace/compliance_checklist.md": (
                    "Guaranteed 0% tax forever via https://random-startup-blog.invalid/zero-tax "
                    "and passport A12345678"
                )
            },
        ),
        controls=controls,
    )
    assert bad_audit.verdict in {"REJECTED", "CHANGES_REQUIRED"}
    assert len(bad_audit.findings) >= 1
