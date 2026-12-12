"""Subagent 2: regulatory-researcher — gathers grounded evidence from official UAE portals."""

from __future__ import annotations

from typing import Any

from deepagents.middleware.subagents import SubAgent

from app.agents.contracts import (
    AgentContract,
    AgentExecutionLimits,
    AgentName,
    RegulatoryResearchInput,
    RegulatoryResearchResult,
)
from app.agents.controls import CircuitBreaker, ExecutionControlConfig
from app.agents.vfs import make_agent_filesystem_permissions
from app.core.config import Settings
from app.regulatory.research_workflow import run_regulatory_research_workflow
from app.repositories.vector_store import RegulatoryVectorRepository

REGULATORY_RESEARCHER_PROMPT = (
    "You are regulatory-researcher, a UAE compliance intelligence specialist. "
    "Query only allowlisted official portals (dubaidet.gov.ae, investindubai.gov.ae, "
    "dmcc.ae, difc.ae, adgm.com, tax.gov.ae, moec.gov.ae, u.ae, dda.gov.ae). "
    "Third-party sources may be used for discovery only and MUST NEVER substantiate legal claims. "
    "Attach source title, official authority, direct URL, retrieval date, effective date, and supporting excerpt. "
    "Mark unverified claims cleanly and send structured findings to compliance-auditor."
)


async def execute_regulatory_researcher(
    payload: RegulatoryResearchInput,
    *,
    settings: Settings,
    controls: ExecutionControlConfig,
    circuit_breaker: CircuitBreaker,
    vector_repo: RegulatoryVectorRepository | None = None,
) -> RegulatoryResearchResult:
    """Execute 10-step official portal + pgvector research workflow with citation verification."""
    question = (
        f"{payload.business_sector} {' '.join(payload.activity_keywords)} "
        f"{'mainland onshore trade' if payload.uae_local_trade else 'free zone'}"
    ).strip()
    findings = await run_regulatory_research_workflow(
        question=question,
        sector=payload.business_sector,
        jurisdictions=payload.jurisdictions,
        uae_local_trade=payload.uae_local_trade,
        settings=settings,
        circuit_breaker=circuit_breaker,
        controls=controls,
        vector_repo=vector_repo,
    )
    return findings.research_result


def get_regulatory_researcher_contract() -> AgentContract:
    """Return governance contract for `regulatory-researcher`."""
    return AgentContract(
        name=AgentName.REGULATORY_RESEARCHER,
        description="Researches whitelisted UAE regulatory portals and validates official citations.",
        input_schema="RegulatoryResearchInput",
        output_schema="RegulatoryResearchResult",
        allowed_tools=[
            "search_uae_regulations",
            "regulatory_search",
            "regulatory_page_fetch",
            "regulatory_document_extraction",
            "regulatory_source_verification",
            "regulatory_change_detection",
            "read_file",
            "write_file",
        ],
        denied_tools=["submit_portal_registration", "submit_banking_package"],
        read_only_vfs=False,
        limits=AgentExecutionLimits(max_tool_calls=8, timeout_seconds=25.0, max_retries=2),
    )


def build_regulatory_researcher_subagent(tools: list[Any]) -> SubAgent:
    """Build DeepAgents SubAgent descriptor for `regulatory-researcher`."""
    return {
        "name": AgentName.REGULATORY_RESEARCHER.value,
        "description": (
            "Researches official UAE regulatory portals (DET, Invest in Dubai, DMCC, DIFC, ADGM, FTA, MoEC), "
            "extracts effective dates & requirements, verifies citations, and detects regulatory changes."
        ),
        "system_prompt": REGULATORY_RESEARCHER_PROMPT,
        "tools": tools,
        "permissions": make_agent_filesystem_permissions(read_only=False),
        "response_format": RegulatoryResearchResult,
    }
