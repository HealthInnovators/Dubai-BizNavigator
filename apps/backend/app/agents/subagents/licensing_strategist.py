"""Subagent 1: licensing-strategist — evaluates Mainland DET vs Free Zone structures."""

from __future__ import annotations

from typing import Any

from deepagents.middleware.subagents import SubAgent

from app.agents.contracts import (
    AgentContract,
    AgentExecutionLimits,
    AgentName,
    LicensingRecommendation,
    LicensingStrategistInput,
)
from app.agents.controls import ExecutionControlConfig, execute_with_controls
from app.agents.vfs import make_agent_filesystem_permissions
from app.licensing.intake import BusinessIntakeProfile
from app.licensing.scoring_engine import evaluate_licensing_options, report_to_agent_recommendation

LICENSING_STRATEGIST_PROMPT = (
    "You are licensing-strategist, a UAE business incorporation specialist. "
    "Evaluate startup profiles against Dubai Mainland (DET Normal & Instant Licence) "
    "and Free Zones (Dubai Internet City, DMCC, DIFC, IFZA, Dubai CommerCity). "
    "Expose transparent weighted scoring across all 11 criteria, trade-offs accepted, visa quotas, "
    "office requirements, mainland trading limits, and clearly distinguish official fees, "
    "third-party quotes, and internal estimates. Cite ONLY verified official UAE URLs."
)


def _score_options(payload: LicensingStrategistInput) -> LicensingRecommendation:
    """Delegate scoring to the explainable 11-criterion weighted Phase 9 licensing engine."""
    intake = BusinessIntakeProfile.from_startup_profile_input(payload.startup_profile)
    report = evaluate_licensing_options(intake, citations=payload.regulatory_context)
    return report_to_agent_recommendation(
        report,
        visas_requested=payload.startup_profile.visa_quota_needed,
    )


async def execute_licensing_strategist(
    payload: LicensingStrategistInput,
    *,
    controls: ExecutionControlConfig,
) -> LicensingRecommendation:
    """Run `licensing-strategist` under execution timeout/retry guardrails."""

    async def _run() -> LicensingRecommendation:
        return _score_options(payload)

    return await execute_with_controls(
        _run,
        timeout_seconds=controls.tool_timeout_seconds,
        max_retries=controls.max_retries,
        backoff_seconds=controls.retry_backoff_seconds,
        operation_name=AgentName.LICENSING_STRATEGIST.value,
    )


def get_licensing_strategist_contract() -> AgentContract:
    """Return authoritative governance contract for `licensing-strategist`."""
    return AgentContract(
        name=AgentName.LICENSING_STRATEGIST,
        description="Compares Dubai Mainland DET vs Free Zones (DIC, DMCC, DIFC, IFZA).",
        input_schema="LicensingStrategistInput",
        output_schema="LicensingRecommendation",
        allowed_tools=["read_file", "write_file"],
        denied_tools=["submit_portal_registration", "submit_banking_package"],
        read_only_vfs=False,
        limits=AgentExecutionLimits(max_tool_calls=6, timeout_seconds=25.0, max_retries=2),
    )


def build_licensing_strategist_subagent(tools: list[Any] | None = None) -> SubAgent:
    """Build DeepAgents SubAgent descriptor for `licensing-strategist`."""
    return {
        "name": AgentName.LICENSING_STRATEGIST.value,
        "description": (
            "Analyzes business models, compares Dubai Mainland (DET) vs Free Zones "
            "(DMCC, DIFC, DIC), visa quotas, office tiers, and cost estimates."
        ),
        "system_prompt": LICENSING_STRATEGIST_PROMPT,
        "tools": tools or [],
        "permissions": make_agent_filesystem_permissions(read_only=False),
        "response_format": LicensingRecommendation,
    }
