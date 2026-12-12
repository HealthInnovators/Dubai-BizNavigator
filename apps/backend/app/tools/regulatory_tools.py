"""Whitelisted UAE regulatory research LangChain tools wrapping Phase 8 services."""

from __future__ import annotations

from typing import Any

from langchain_core.tools import tool

from app.agents.contracts import RegulatoryCitation
from app.agents.controls import CircuitBreaker
from app.core.config import Settings
from app.regulatory.source_registry import (
    OFFICIAL_UAE_DOMAINS,
    OfficialRegulatorySourceRegistry,
    is_official_uae_url,
)
from app.regulatory.tavily_engine import (
    regulatory_change_detection,
    regulatory_document_extraction,
    regulatory_page_fetch,
    regulatory_search,
    regulatory_source_verification,
)

__all__ = [
    "OFFICIAL_UAE_DOMAINS",
    "build_regulatory_lookup_tool",
    "build_regulatory_tools",
    "is_official_uae_url",
    "search_official_uae_portals",
]


async def search_official_uae_portals(
    *,
    query: str,
    jurisdictions: list[str],
    settings: Settings,
    circuit_breaker: CircuitBreaker,
    timeout_seconds: float = 15.0,
    max_retries: int = 1,
) -> tuple[list[RegulatoryCitation], list[str], str]:
    """Retrieve official UAE regulatory citations strictly excluding non-official claims."""
    citations, discovery, rejected, mode = await regulatory_search(
        query=query,
        jurisdictions=jurisdictions,
        settings=settings,
        circuit_breaker=circuit_breaker,
        include_third_party_discovery=False,
        timeout_seconds=timeout_seconds,
        max_retries=max_retries,
    )
    all_rejected = list(dict.fromkeys([*rejected, *(d.url for d in discovery)]))
    return citations, all_rejected, mode


def build_regulatory_lookup_tool(settings: Settings, circuit_breaker: CircuitBreaker) -> Any:
    """Backward-compatible single lookup tool builder."""

    @tool("search_uae_regulations")
    async def search_uae_regulations(
        query: str, jurisdiction: str = "Dubai"
    ) -> list[dict[str, Any]]:
        """Search whitelisted UAE official business setup portals (DET, Invest in Dubai, DMCC, DIFC, ADGM, FTA)."""
        citations, _, _ = await search_official_uae_portals(
            query=query,
            jurisdictions=[jurisdiction],
            settings=settings,
            circuit_breaker=circuit_breaker,
            timeout_seconds=settings.AGENT_WORKFLOW_TIMEOUT_SECONDS,
        )
        return [c.model_dump(mode="json") for c in citations]

    return search_uae_regulations


def build_regulatory_tools(settings: Settings, circuit_breaker: CircuitBreaker) -> list[Any]:
    """Construct all 5 Phase 8 regulatory research LangChain `@tool` tools."""
    registry = OfficialRegulatorySourceRegistry(settings)

    @tool("regulatory_search")
    async def regulatory_search_tool(
        query: str,
        jurisdiction: str = "Dubai",
        include_third_party_discovery: bool = False,
    ) -> dict[str, Any]:
        """Search official UAE portals via Tavily with strict official domain restrictions."""
        citations, discovery, rejected, mode = await regulatory_search(
            query=query,
            jurisdictions=[jurisdiction],
            settings=settings,
            circuit_breaker=circuit_breaker,
            registry=registry,
            include_third_party_discovery=include_third_party_discovery,
            timeout_seconds=settings.REGULATORY_FETCH_TIMEOUT_SECONDS,
        )
        return {
            "mode": mode,
            "official_citations": [c.model_dump(mode="json") for c in citations],
            "third_party_discovery_only": [d.model_dump(mode="json") for d in discovery],
            "rejected_urls": rejected,
        }

    @tool("regulatory_page_fetch")
    async def regulatory_page_fetch_tool(url: str) -> dict[str, Any]:
        """Fetch official UAE regulatory page content (blocks non-official domains)."""
        return await regulatory_page_fetch(
            url=url,
            settings=settings,
            circuit_breaker=circuit_breaker,
            registry=registry,
        )

    @tool("regulatory_document_extraction")
    async def regulatory_document_extraction_tool(
        raw_text: str,
        source_url: str,
        title: str,
        authority: str | None = None,
        jurisdiction: str | None = None,
    ) -> dict[str, Any]:
        """Extract effective dates, fees, activity codes, deadlines, and compliance rules."""
        extracted = regulatory_document_extraction(
            raw_text=raw_text,
            source_url=source_url,
            title=title,
            authority=authority,
            jurisdiction=jurisdiction,
            registry=registry,
        )
        return extracted.model_dump(mode="json")

    @tool("regulatory_source_verification")
    async def regulatory_source_verification_tool(
        citations: list[dict[str, Any]],
        claims: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Verify official authority citations and exclude unverified or third-party-only claims."""
        parsed = [RegulatoryCitation.model_validate(c) for c in citations]
        report = regulatory_source_verification(
            citations=parsed,
            claims=claims,
            registry=registry,
        )
        return report.model_dump(mode="json")

    @tool("regulatory_change_detection")
    async def regulatory_change_detection_tool(
        source_key: str,
        authority: str,
        source_url: str,
        new_text: str,
        previous_hash: str | None = None,
        previous_text: str | None = None,
        effective_date: str | None = None,
    ) -> dict[str, Any]:
        """Detect changes in official regulatory text across fees, taxes, VAT, UBO, AML, or deadlines."""
        diff = regulatory_change_detection(
            source_key=source_key,
            authority=authority,
            source_url=source_url,
            new_text=new_text,
            previous_hash=previous_hash,
            previous_text=previous_text,
            effective_date=effective_date,
        )
        return diff.model_dump(mode="json")

    return [
        build_regulatory_lookup_tool(settings, circuit_breaker),
        regulatory_search_tool,
        regulatory_page_fetch_tool,
        regulatory_document_extraction_tool,
        regulatory_source_verification_tool,
        regulatory_change_detection_tool,
    ]
