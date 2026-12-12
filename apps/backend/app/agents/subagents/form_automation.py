"""Subagent 3: form-automation-agent — drafts HITL-gated registration payloads cleanly."""

from __future__ import annotations

from typing import Any

from deepagents.middleware.subagents import SubAgent

from app.agents.contracts import (
    ActivityCodeEntry,
    AgentContract,
    AgentExecutionLimits,
    AgentName,
    FormAutomationInput,
    FounderInput,
    RegistrationPayload,
    ShareholderEntry,
)
from app.agents.controls import ExecutionControlConfig, execute_with_controls
from app.agents.vfs import make_agent_filesystem_permissions
from app.registration.adapters import get_authority_adapter

FORM_AUTOMATION_PROMPT = (
    "You are form-automation-agent, a Dubai corporate formation drafter. "
    "Structure founders, shareholders, UBOs, ISIC/authority activity codes, and 3+ trade name candidates. "
    "Flag any missing KYC documents explicitly instead of inventing fields. "
    "NEVER submit external portal applications unless hitl_approved is explicitly authorized via Gate 2."
)


def _draft_registration_payload(payload: FormAutomationInput) -> RegistrationPayload:
    profile = payload.startup_profile
    clean_base = profile.company_name.strip()
    is_freezone = payload.selected_pathway == "FreeZone"
    legal_form = (
        f"{payload.selected_authority} FZ-LLC"
        if is_freezone
        else "Mainland Limited Liability Company (LLC)"
    )

    trade_names = [
        f"{clean_base} Technologies",
        f"{clean_base} Cloud Solutions",
        f"{clean_base} Middle East",
    ]
    if clean_base not in trade_names:
        trade_names.insert(0, clean_base)

    sector_l = profile.industry_sector.lower()
    if any(k in sector_l for k in ("saas", "software", "ai", "tech", "cloud")):
        activities = [
            ActivityCodeEntry(
                code="6201-01",
                authority=payload.selected_authority,
                title="Computer Systems & Software Designing (SaaS)",
                requires_external_approval=False,
            ),
            ActivityCodeEntry(
                code="6311-02",
                authority=payload.selected_authority,
                title="Data Processing & Cloud Infrastructure Hosting",
                requires_external_approval=False,
            ),
        ]
    else:
        activities = [
            ActivityCodeEntry(
                code="7020-01",
                authority=payload.selected_authority,
                title=f"Commercial & Consultancy Operations — {profile.industry_sector}",
                requires_external_approval=any(
                    k in sector_l for k in ("fintech", "crypto", "health", "edtech")
                ),
            )
        ]

    founders = profile.founders or [
        FounderInput(
            full_name="Authorized Lead Founder (Pending KYC Verification)",
            nationality="International",
            is_uae_resident=False,
            ownership_percentage=100.0,
            role_title="Managing Director & Shareholder",
        )
    ]

    shareholders = [
        ShareholderEntry(
            holder_name=f.full_name,
            holder_type="individual",
            nationality_or_jurisdiction=f.nationality,
            ownership_percentage=f.ownership_percentage,
            is_ubo=f.ownership_percentage >= 25.0,
        )
        for f in founders
    ]

    missing_docs = [
        "Verified S3 KYC Reference for Founder Passport Copy (no raw passport stored in DB)",
        "High-resolution Passport Photograph (white background)",
    ]
    if not any(f.is_uae_resident for f in founders):
        missing_docs.append("UAE Entry Stamp / UID Number (issued upon initial entry/application)")
    if payload.selected_pathway == "Mainland_DET" and profile.office_preference in {
        "serviced_office",
        "physical_lease",
    }:
        missing_docs.append("Ejari Tenancy Contract Reference")

    validation_errors: list[str] = []
    adapter = get_authority_adapter(payload.selected_authority)
    total_pct = sum(s.ownership_percentage for s in shareholders)
    if abs(total_pct - 100.0) > 0.01:
        validation_errors.append(
            f"Shareholder equity percentages must sum to 100.0% (currently {total_pct:.2f}%)."
        )

    licence_track = (
        "Instant_Track"
        if payload.selected_pathway == "Mainland_DET" and profile.visa_quota_needed <= 3
        else "Standard_Commercial"
    )
    required_by_authority = adapter.required_fields(licence_track)
    if (
        payload.selected_pathway == "Mainland_DET"
        and "ejari_tenancy_contract_ref" in required_by_authority
    ):
        missing_docs.append(f"Authority requirement ({adapter.authority_code}): Ejari Reference")

    return RegistrationPayload(
        target_authority=payload.selected_authority,
        entity_legal_form=legal_form,
        licence_category=payload.locked_recommendation.license_category,
        licence_track=licence_track,
        trade_name_candidates=trade_names[:4],
        activity_codes=activities,
        founders_redacted=founders,
        shareholders=shareholders,
        ubo_declaration_required=any(s.is_ubo for s in shareholders),
        missing_required_documents=missing_docs,
        submission_ready=len(validation_errors) == 0,
        hitl_approved=False,
        validation_errors=validation_errors,
    )


async def execute_form_automation(
    payload: FormAutomationInput,
    *,
    controls: ExecutionControlConfig,
) -> RegistrationPayload:
    """Execute `form-automation-agent` safely preparing registration payload."""

    async def _run() -> RegistrationPayload:
        return _draft_registration_payload(payload)

    return await execute_with_controls(
        _run,
        timeout_seconds=controls.tool_timeout_seconds,
        max_retries=controls.max_retries,
        backoff_seconds=controls.retry_backoff_seconds,
        operation_name=AgentName.FORM_AUTOMATION_AGENT.value,
    )


def get_form_automation_contract() -> AgentContract:
    """Return authoritative contract for `form-automation-agent`."""
    return AgentContract(
        name=AgentName.FORM_AUTOMATION_AGENT,
        description="Prepares HITL-gated corporate registration & MOA/UBO payloads.",
        input_schema="FormAutomationInput",
        output_schema="RegistrationPayload",
        allowed_tools=["read_file", "write_file"],
        denied_tools=["execute_government_portal_submission"],
        read_only_vfs=False,
        limits=AgentExecutionLimits(max_tool_calls=6, timeout_seconds=20.0, max_retries=2),
    )


def build_form_automation_subagent(tools: list[Any] | None = None) -> SubAgent:
    """Build DeepAgents SubAgent descriptor for `form-automation-agent`."""
    return {
        "name": AgentName.FORM_AUTOMATION_AGENT.value,
        "description": (
            "Prepares Dubai company registration payloads, trade name candidates, activity codes, "
            "shareholding, and UBO tables without premature submission."
        ),
        "system_prompt": FORM_AUTOMATION_PROMPT,
        "tools": tools or [],
        "permissions": make_agent_filesystem_permissions(read_only=False),
        "response_format": RegistrationPayload,
    }
