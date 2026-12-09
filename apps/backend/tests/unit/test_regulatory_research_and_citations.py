"""Unit tests for Phase 8 UAE Regulatory Source Registry, Tavily Tools, Verification & Diffing."""

from __future__ import annotations

from app.agents.contracts import (
    ComplianceAuditInput,
    RegulatoryCitation,
    RegulatoryResearchResult,
    StartupProfileInput,
)
from app.agents.controls import CircuitBreaker, ExecutionControlConfig
from app.agents.subagents.compliance_auditor import execute_compliance_auditor
from app.core.config import Environment, Settings
from app.regulatory.source_registry import OfficialRegulatorySourceRegistry, SourceTrustStatus
from app.regulatory.tavily_engine import (
    ChangeCategory,
    regulatory_change_detection,
    regulatory_document_extraction,
    regulatory_page_fetch,
    regulatory_source_verification,
)
from app.tools.regulatory_tools import build_regulatory_tools


def _test_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        REGULATORY_SOURCE_REGISTRY_JSON=(
            '[{"source_key": "dsoa_authority", "authority": "Dubai Silicon Oasis", '
            '"jurisdiction": "DSO Free Zone", "base_url": "https://www.dso.ae/", '
            '"domain": "dso.ae", "category_tags": ["licensing"], '
            '"applicable_sectors": ["tech", "hardware"], "is_official": true}]'
        ),
    )


def test_source_registry_covers_initial_official_portals_and_is_extensible() -> None:
    """Registry includes all Phase 8 Section 1 UAE portals and supports JSON extension."""
    settings = _test_settings()
    reg = OfficialRegulatorySourceRegistry(settings)
    allowed_domains = set(reg.get_allowed_domains())

    expected_domains = {
        "investindubai.gov.ae",
        "dubaidet.gov.ae",
        "dmcc.ae",
        "difc.ae",
        "adgm.com",
        "tax.gov.ae",
        "moec.gov.ae",
        "u.ae",
        "dso.ae",
    }
    assert expected_domains.issubset(allowed_domains)

    # Third-party portals must NEVER gain official authority status
    trust_tp, entry_tp = reg.classify_source_url(
        "https://random-dubai-consulting-blog.example/setup"
    )
    assert trust_tp == SourceTrustStatus.THIRD_PARTY_DISCOVERY_ONLY
    assert entry_tp is None

    # Non-HTTPS URLs must be rejected immediately
    trust_http, _ = reg.classify_source_url("http://www.dubaidet.gov.ae/")
    assert trust_http == SourceTrustStatus.REJECTED_UNSAFE_OR_INVALID

    # Sector filter scopes sources accurately instead of asserting irrelevant authorities
    retail_sources = reg.list_sources(sector="retail", official_only=True)
    retail_auths = {s.authority for s in retail_sources}
    assert "Dubai DET" in retail_auths
    assert "Dubai VARA" not in retail_auths


async def test_page_fetch_blocks_unofficial_urls_and_extracts_claims() -> None:
    """`regulatory_page_fetch` blocks non-official hosts & extracts fees, dates, & ISIC codes."""
    settings = _test_settings()
    breaker = CircuitBreaker(name="unit_reg_test")

    blocked = await regulatory_page_fetch(
        url="https://unofficial-agent-blog.example/uae-visa-guide",
        settings=settings,
        circuit_breaker=breaker,
    )
    assert blocked["fetched"] is False
    assert blocked["trust_status"] == SourceTrustStatus.THIRD_PARTY_DISCOVERY_ONLY.value

    official = await regulatory_page_fetch(
        url="https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
        settings=settings,
        circuit_breaker=breaker,
    )
    assert official["fetched"] is True

    extracted = regulatory_document_extraction(
        raw_text=(
            "Effective 2025-02-15 Dubai DET Commercial Licence Activity Code 6201001 requires "
            "AED 15,000 fee and Corporate Tax AED 375,000 threshold alignment under UBO rules."
        ),
        source_url="https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
        title="DET Commercial Licensing Notice",
    )
    assert extracted.effective_date == "2025-02-15"
    assert 15000.0 in extracted.extracted_fees_aed
    assert "6201001" in extracted.activity_codes
    assert extracted.tax_or_vat_rules
    assert extracted.ubo_or_aml_rules


def test_source_verification_excludes_unverified_and_third_party_claims() -> None:
    """Only official citations with full metadata substantiate claims; third-party claims stay excluded."""
    citations = [
        RegulatoryCitation(
            authority="Dubai DET",
            title="DET Mainland Guidance",
            url="https://www.dubaidet.gov.ae/en/services-and-licenses/business-setup",
            effective_date="2025-01-15",
            retrieval_date="2026-12-09",
            summary="Mainland LLC permits 100% foreign ownership across commercial activities.",
            supporting_excerpt="Mainland LLC permits 100% foreign ownership.",
        ),
        RegulatoryCitation(
            authority="Third Party Blog",
            title="Cheap Dubai LLC Tips",
            url="https://thirdparty-setup-agency.example/freezone",
            retrieval_date="2026-12-09",
            summary="Guaranteed tax zero forever.",
            supporting_excerpt="Guaranteed tax zero forever.",
        ),
    ]
    report = regulatory_source_verification(
        citations=citations,
        claims=[
            {"claim": "Unsourced zero fee waiver", "source_url": "", "supporting_excerpt": ""},
        ],
    )
    assert len(report.verified_citations) == 1
    assert report.verified_citations[0].authority == "Dubai DET"
    assert "https://thirdparty-setup-agency.example/freezone" in report.third_party_discovery_urls
    assert len(report.unverified_claims) >= 2
    assert all(item["excluded_from_recommendations"] is True for item in report.unverified_claims)


def test_regulatory_change_detection_categories_and_safety_flags() -> None:
    """Change detector classifies fee, VAT, UBO, AML, & deadline updates with review gates."""
    fee_diff = regulatory_change_detection(
        source_key="dmcc_free_zone",
        authority="DMCC",
        source_url="https://www.dmcc.ae/fees",
        new_text="DMCC Flexi-Desk Annual Fee updated to AED 38,500 effective 2026-01-01.",
        previous_hash="abc123",
        previous_text="DMCC Flexi-Desk Annual Fee is AED 32,000.",
        effective_date="2026-01-01",
    )
    assert fee_diff.changed is True
    assert fee_diff.change_category == ChangeCategory.FEE_CHANGE
    assert fee_diff.requires_human_review is True
    assert fee_diff.auto_modify_approved_payloads is False

    vat_diff = regulatory_change_detection(
        source_key="uae_fta_tax_portal",
        authority="UAE Federal Tax Authority",
        source_url="https://tax.gov.ae/en/vat",
        new_text="Mandatory VAT invoicing deadline updated within 14 days of supply.",
        previous_hash="prev_vat",
        previous_text="Old VAT text.",
    )
    assert vat_diff.change_category == ChangeCategory.VAT_CHANGE

    ubo_diff = regulatory_change_detection(
        source_key="uae_ministry_of_economy",
        authority="UAE Ministry of Economy",
        source_url="https://www.moec.gov.ae/ubo",
        new_text="Cabinet Resolution 109/2023 UBO Beneficial Owner amendment takes effect.",
        previous_hash="prev_ubo",
        previous_text="Prior UBO text.",
    )
    assert ubo_diff.change_category == ChangeCategory.UBO_CHANGE

    no_diff = regulatory_change_detection(
        source_key="dmcc_free_zone",
        authority="DMCC",
        source_url="https://www.dmcc.ae/fees",
        new_text="DMCC text",
        previous_hash=regulatory_change_detection(
            source_key="dmcc_free_zone",
            authority="DMCC",
            source_url="https://www.dmcc.ae/fees",
            new_text="DMCC text",
        ).new_hash,
    )
    assert no_diff.changed is False
    assert no_diff.change_category == ChangeCategory.NO_CHANGE


async def test_regulatory_tool_suite_and_compliance_auditor_citation_check() -> None:
    """All 5 Phase 8 LangChain tools exist and compliance-auditor enforces citation quality."""
    settings = _test_settings()
    breaker = CircuitBreaker(name="unit_tools")
    tools = build_regulatory_tools(settings, breaker)
    tool_names = {t.name for t in tools}
    assert {
        "search_uae_regulations",
        "regulatory_search",
        "regulatory_page_fetch",
        "regulatory_document_extraction",
        "regulatory_source_verification",
        "regulatory_change_detection",
    }.issubset(tool_names)

    bad_audit = await execute_compliance_auditor(
        ComplianceAuditInput(
            tenant_id="t1",
            workflow_id="regulatory-research",
            startup_profile=StartupProfileInput(
                company_name="Citation Test FZCO",
                industry_sector="B2B SaaS",
                revenue_model="Subscription",
            ),
            regulatory_research=RegulatoryResearchResult(
                citations=[
                    RegulatoryCitation(
                        authority="Unverified Blog",
                        title="Fake Citation",
                        url="https://unofficial-blog.example/fake",
                        retrieval_date="2026-12-09",
                        summary="Claim",
                        supporting_excerpt="",
                        verified=False,
                    )
                ],
                corporate_tax_summary="9%",
                vat_summary="5%",
            ),
        ),
        controls=ExecutionControlConfig(),
    )
    assert bad_audit.citation_grounding_passed is False
    assert bad_audit.verdict in {"CHANGES_REQUIRED", "REJECTED"}
