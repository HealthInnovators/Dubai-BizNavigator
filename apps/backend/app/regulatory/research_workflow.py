"""10-step UAE regulatory research workflow and compliance-auditor handoff."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.agents.contracts import (
    ComplianceAuditInput,
    ComplianceAuditResult,
    RegulatoryCitation,
    RegulatoryResearchResult,
    StartupProfileInput,
)
from app.agents.controls import CircuitBreaker, ExecutionControlConfig
from app.core.config import Settings
from app.regulatory.embeddings import generate_embedding
from app.regulatory.source_registry import (
    OfficialRegulatorySourceRegistry,
    TrustedSourceEntry,
)
from app.regulatory.tavily_engine import (
    ExtractedRegulatoryDocument,
    regulatory_document_extraction,
    regulatory_search,
    regulatory_source_verification,
)
from app.repositories.vector_store import RegulatoryVectorRepository


class RegulatoryConflictNote(BaseModel):
    """Structured cross-check note highlighting jurisdictional or version differences."""

    topic: str
    description: str
    authorities_compared: list[str] = Field(default_factory=list)
    resolution_guidance: str


class StructuredRegulatoryFindings(BaseModel):
    """Complete 10-step UAE regulatory research package with verified citations."""

    question: str
    identified_authorities: list[str] = Field(default_factory=list)
    identified_jurisdictions: list[str] = Field(default_factory=list)
    queried_source_keys: list[str] = Field(default_factory=list)
    effective_dates: dict[str, str] = Field(default_factory=dict)
    extracted_documents: list[ExtractedRegulatoryDocument] = Field(default_factory=list)
    conflicts_detected: list[RegulatoryConflictNote] = Field(default_factory=list)
    verified_citations: list[RegulatoryCitation] = Field(default_factory=list)
    unverified_claims: list[dict[str, Any]] = Field(default_factory=list)
    authoritative_recommendations: list[str] = Field(default_factory=list)
    excluded_third_party_urls: list[str] = Field(default_factory=list)
    rejected_urls: list[str] = Field(default_factory=list)
    auditor_verdict: ComplianceAuditResult | None = None
    research_result: RegulatoryResearchResult
    workflow_steps_executed: list[str] = Field(default_factory=list)
    executed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


def step_1_identify_applicable_authorities(
    *,
    question: str,
    sector: str,
    jurisdictions: list[str],
    uae_local_trade: bool,
) -> list[str]:
    """Step 1: Determine specifically relevant UAE regulatory authorities (avoiding blanket claims)."""
    text = f"{question} {sector} {' '.join(jurisdictions)}".lower()
    authorities: list[str] = []
    if uae_local_trade or any(k in text for k in ("mainland", "det", "invest in dubai", "local")):
        authorities.extend(["Dubai DET", "Invest in Dubai"])
    if any(
        k in text
        for k in ("saas", "software", "tech", "ai", "cloud", "internet city", "dda", "dic")
    ):
        authorities.append("Dubai Internet City / DDA")
    if any(k in text for k in ("dmcc", "commodities", "trading", "export")):
        authorities.append("DMCC")
    if any(k in text for k in ("fintech", "payments", "dfsa", "financial", "difc")):
        authorities.extend(["DIFC", "Central Bank of the UAE"])
    if any(k in text for k in ("adgm", "spv", "holding")):
        authorities.append("ADGM")
    if any(k in text for k in ("crypto", "virtual asset", "web3", "token", "vara")):
        authorities.append("Dubai VARA")
    if any(k in text for k in ("ecommerce", "commercity")):
        authorities.append("Dubai CommerCity")

    if not authorities:
        authorities.extend(["Dubai DET", "Invest in Dubai", "Dubai Internet City / DDA", "DMCC"])

    # Federal authorities governing tax, VAT, UBO, AML & federal commercial baselines
    authorities.extend(
        ["UAE Federal Tax Authority", "UAE Ministry of Economy", "UAE Official Government Portal"]
    )
    return list(dict.fromkeys(authorities))


def step_2_identify_applicable_jurisdictions(
    *,
    question: str,
    requested_jurisdictions: list[str],
    uae_local_trade: bool,
) -> list[str]:
    """Step 2: Normalize applicable Dubai/UAE jurisdictions."""
    result: list[str] = list(dict.fromkeys(j.strip() for j in requested_jurisdictions if j.strip()))
    q_low = question.lower()
    if uae_local_trade or "mainland" in q_low or "det" in q_low:
        result.append("Dubai Mainland (DET)")
    if not result:
        result.extend(
            ["Dubai Mainland (DET)", "Dubai Internet City (DDA)", "DMCC Free Zone", "UAE Federal"]
        )
    else:
        result.append("UAE Federal")
    return list(dict.fromkeys(result))


def step_3_search_source_registry(
    *,
    registry: OfficialRegulatorySourceRegistry,
    authorities: list[str],
    sector: str,
) -> list[TrustedSourceEntry]:
    """Step 3: Query configured official UAE source directory."""
    matched: list[TrustedSourceEntry] = []
    auth_low = {a.lower() for a in authorities}
    for src in registry.list_sources(official_only=True):
        if src.authority.lower() in auth_low or any(
            a in src.authority.lower() or src.authority.lower() in a for a in auth_low
        ):
            matched.append(src)
    if not matched:
        matched = registry.list_sources(sector=sector or None, official_only=True)
    return matched


def step_7_cross_check_conflicts(
    *,
    extracted_docs: list[ExtractedRegulatoryDocument],
    uae_local_trade: bool,
) -> list[RegulatoryConflictNote]:
    """Step 7: Cross-check conflicting fee, trade scope, or effective date rules across authorities."""
    conflicts: list[RegulatoryConflictNote] = []
    mainland_present = any(
        "mainland" in d.jurisdiction.lower() or "det" in d.authority.lower() for d in extracted_docs
    )
    freezone_present = any(
        any(
            fz in d.jurisdiction.lower()
            for fz in ("free zone", "dmcc", "difc", "dda", "internet city")
        )
        for d in extracted_docs
    )
    if mainland_present and freezone_present:
        conflicts.append(
            RegulatoryConflictNote(
                topic="Mainland Onshore Trade Scope vs Free Zone Restrictions",
                description=(
                    "Mainland DET entities may invoice UAE onshore clients and government bodies directly, "
                    "whereas Free Zone entities face restrictions for direct UAE onshore commercial trading without "
                    "permitted Mainland branches or local distributors."
                ),
                authorities_compared=["Dubai DET", "Free Zone Authorities (DIC/DMCC/DIFC)"],
                resolution_guidance=(
                    "Select Dubai DET Mainland if direct UAE onshore B2G/retail trade is mandatory; "
                    "use Free Zone (e.g. DIC/DMCC) for international B2B SaaS/export."
                    if uae_local_trade
                    else "Evaluate Free Zone vs Mainland DET trade requirements with founder sign-off at HITL Gate 1."
                ),
            )
        )

    fee_authorities = {
        d.authority: d.extracted_fees_aed for d in extracted_docs if d.extracted_fees_aed
    }
    if len(fee_authorities) >= 2:
        conflicts.append(
            RegulatoryConflictNote(
                topic="Multi-Authority Fee Schedule Divergence",
                description=(
                    "Observed distinct AED fee/threshold figures across consulted portals; figures apply strictly "
                    "to their respective issuing authority or statutory threshold (never extrapolate across zones)."
                ),
                authorities_compared=list(fee_authorities.keys()),
                resolution_guidance="Pin fee estimates directly to the selected target jurisdiction URL and effective date.",
            )
        )
    return conflicts


async def run_regulatory_research_workflow(
    *,
    question: str,
    sector: str,
    jurisdictions: list[str],
    uae_local_trade: bool,
    settings: Settings,
    circuit_breaker: CircuitBreaker,
    controls: ExecutionControlConfig | None = None,
    vector_repo: RegulatoryVectorRepository | None = None,
    registry: OfficialRegulatorySourceRegistry | None = None,
    additional_claims: list[dict[str, Any]] | None = None,
) -> StructuredRegulatoryFindings:
    """Execute the full 10-step Phase 8 UAE Regulatory Research & Verification pipeline."""
    steps_done: list[str] = []
    reg = registry or OfficialRegulatorySourceRegistry(settings)
    cfg = controls or ExecutionControlConfig()

    # Step 1 & 2
    authorities = step_1_identify_applicable_authorities(
        question=question,
        sector=sector,
        jurisdictions=jurisdictions,
        uae_local_trade=uae_local_trade,
    )
    steps_done.append("1_identify_applicable_authorities")

    resolved_jurisdictions = step_2_identify_applicable_jurisdictions(
        question=question,
        requested_jurisdictions=jurisdictions,
        uae_local_trade=uae_local_trade,
    )
    steps_done.append("2_identify_applicable_jurisdictions")

    # Step 3
    registry_entries = step_3_search_source_registry(
        registry=reg,
        authorities=authorities,
        sector=sector,
    )
    steps_done.append("3_search_official_source_registry")

    # Step 4: Retrieve from pgvector KB (if session supplied) + Tavily/Official search
    kb_citations: list[RegulatoryCitation] = []
    if vector_repo is not None:
        query_emb = await generate_embedding(
            f"{question} {sector} {' '.join(resolved_jurisdictions)}",
            settings=settings,
            dimensions=settings.PGVECTOR_DIMENSIONS,
        )
        kb_hits = await vector_repo.semantic_search(
            query_embedding=query_emb,
            activity=sector or None,
            current_only=True,
            limit=4,
        )
        for chunk, _score in kb_hits:
            verified_ts = (chunk.last_verified_at or chunk.retrieval_timestamp).date().isoformat()
            kb_citations.append(
                RegulatoryCitation(
                    authority=chunk.source_authority,
                    jurisdiction=chunk.jurisdiction,
                    title=chunk.document_title or f"{chunk.source_authority} Regulation",
                    url=chunk.official_source_url,
                    publication_date=chunk.publication_date.isoformat()
                    if chunk.publication_date
                    else None,
                    effective_date=chunk.effective_date.isoformat()
                    if chunk.effective_date
                    else None,
                    retrieval_date=verified_ts,
                    summary=chunk.content[:500],
                    supporting_excerpt=chunk.content[:280],
                    evidence_reference=f"kb:v{chunk.version}#chunk{chunk.chunk_index}",
                    trust_status="official_authority",
                    verified=True,
                    is_whitelisted_domain=True,
                    is_sample_data=False,
                )
            )

    live_citations, discovery_hits, rejected_urls, mode = await regulatory_search(
        query=question,
        jurisdictions=resolved_jurisdictions,
        settings=settings,
        circuit_breaker=circuit_breaker,
        registry=reg,
        include_third_party_discovery=settings.REGULATORY_ALLOW_THIRD_PARTY_DISCOVERY,
        timeout_seconds=cfg.tool_timeout_seconds,
        max_retries=cfg.max_retries,
    )
    all_raw_citations = [*kb_citations, *live_citations]
    # Deduplicate by URL preferring KB/live verified entries
    seen_urls: dict[str, RegulatoryCitation] = {}
    for cit in all_raw_citations:
        if cit.url not in seen_urls:
            seen_urls[cit.url] = cit
    merged_citations = list(seen_urls.values())
    steps_done.append("4_retrieve_relevant_documents")

    # Step 5 & 6: Extract requirements and effective dates
    extracted_docs: list[ExtractedRegulatoryDocument] = []
    effective_dates: dict[str, str] = {}
    for cit in merged_citations:
        ext = regulatory_document_extraction(
            raw_text=cit.summary,
            source_url=cit.url,
            title=cit.title,
            authority=cit.authority,
            jurisdiction=cit.jurisdiction,
            publication_date=cit.publication_date,
            effective_date=cit.effective_date,
            is_sample_data=cit.is_sample_data,
            registry=reg,
        )
        extracted_docs.append(ext)
        if ext.effective_date:
            effective_dates[cit.url] = ext.effective_date
    steps_done.append("5_extract_applicable_requirements")
    steps_done.append("6_identify_effective_dates")

    # Step 7: Cross-check conflicting information
    conflicts = step_7_cross_check_conflicts(
        extracted_docs=extracted_docs,
        uae_local_trade=uae_local_trade,
    )
    steps_done.append("7_cross_check_conflicting_information")

    # Step 8 & 9: Verify citations, exclude unverified claims, build authoritative findings
    verification = regulatory_source_verification(
        citations=merged_citations,
        claims=additional_claims,
        registry=reg,
    )
    verified_citations = verification.verified_citations
    authoritative_recommendations: list[str] = []
    for ext in extracted_docs:
        if any(c.url == ext.source_url for c in verified_citations):
            for req in ext.key_requirements[:2]:
                authoritative_recommendations.append(
                    f"[{ext.authority} | eff. {ext.effective_date or 'unspecified'} | {ext.source_url}] {req}"
                )
    steps_done.append("8_produce_structured_findings")
    steps_done.append("9_attach_source_citations")

    sector_lower = (sector or "").lower()
    special_approvals: list[str] = []
    if any(k in sector_lower for k in ("fintech", "payment", "crypto", "exchange")):
        special_approvals.append("DFSA / CBUAE / VARA financial activity prior approval assessment")
    if any(k in sector_lower for k in ("health", "med", "clinic")):
        special_approvals.append("Dubai Health Authority (DHA) professional approval")
    if any(k in sector_lower for k in ("edtech", "school", "training")):
        special_approvals.append("Knowledge and Human Development Authority (KHDA) NOC")
    if not special_approvals:
        special_approvals.append(
            "No external ministry pre-approval identified for standard commercial/tech setup"
        )

    evidence_mode = (
        "hybrid_kb_search"
        if kb_citations and mode == "live_search"
        else ("live_search" if mode == "live_search" else "sample_reference")
    )

    research_result = RegulatoryResearchResult(
        citations=verified_citations,
        unverified_claims=verification.unverified_claims,
        conflicts_detected=[c.model_dump(mode="json") for c in conflicts],
        identified_authorities=authorities,
        identified_jurisdictions=resolved_jurisdictions,
        corporate_tax_summary=(
            "UAE Corporate Tax: 0% up to AED 375,000 taxable profit and 9% above AED 375,000; "
            "Qualifying Free Zone Persons may qualify for 0% on Qualifying Income if statutory substance rules are met."
        ),
        vat_summary=(
            "UAE VAT (5%): Mandatory registration above AED 375,000 taxable supplies; "
            "voluntary registration permitted from AED 187,500."
        ),
        special_approvals_required=special_approvals,
        ubo_and_aml_obligations=[
            "Cabinet Resolution 109/2023 Ultimate Beneficial Owner (UBO >= 25%) register & filing",
            "goAML registration evaluation if carrying out Designated Non-Financial Business (DNFBP) activities",
        ],
        validated_urls=[c.url for c in verified_citations],
        rejected_urls=list(dict.fromkeys([*rejected_urls, *verification.rejected_urls])),
        third_party_discovery_urls=list(
            dict.fromkeys(
                [*(d.url for d in discovery_hits), *verification.third_party_discovery_urls]
            )
        ),
        evidence_mode=evidence_mode,
    )

    # Step 10: Hand off findings cleanly to compliance-auditor for independent verification
    from app.agents.subagents.compliance_auditor import execute_compliance_auditor

    audit_input = ComplianceAuditInput(
        tenant_id="regulatory-engine",
        workflow_id="regulatory-research",
        startup_profile=StartupProfileInput(
            company_name="Research Evaluation Target",
            industry_sector=sector or "General Commercial",
            revenue_model="Operating Entity",
            uae_local_trade=uae_local_trade,
        ),
        licensing_recommendation=None,
        regulatory_research=research_result,
        registration_payload=None,
        banking_package=None,
        vfs_snapshot={},
    )
    auditor_verdict = await execute_compliance_auditor(audit_input, controls=cfg)
    steps_done.append("10_send_findings_to_compliance_auditor")

    return StructuredRegulatoryFindings(
        question=question,
        identified_authorities=authorities,
        identified_jurisdictions=resolved_jurisdictions,
        queried_source_keys=[s.source_key for s in registry_entries],
        effective_dates=effective_dates,
        extracted_documents=extracted_docs,
        conflicts_detected=conflicts,
        verified_citations=verified_citations,
        unverified_claims=verification.unverified_claims,
        authoritative_recommendations=authoritative_recommendations,
        excluded_third_party_urls=research_result.third_party_discovery_urls,
        rejected_urls=research_result.rejected_urls,
        auditor_verdict=auditor_verdict,
        research_result=research_result,
        workflow_steps_executed=steps_done,
    )
