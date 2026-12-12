"""Durable LangGraph StateGraph orchestrating the multi-agent Dubai setup lifecycle."""

from __future__ import annotations

import asyncio
import json
import operator
import uuid
from contextlib import nullcontext
from typing import Annotated, Any, Literal, TypedDict

from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import interrupt

from app.agents.contracts import (
    AgentName,
    BankingReadinessInput,
    BankingReadinessPackage,
    ComplianceAuditInput,
    ComplianceAuditResult,
    FormAutomationInput,
    HITLDecisionPayload,
    LicensingRecommendation,
    LicensingStrategistInput,
    RegistrationPayload,
    RegulatoryResearchInput,
    RegulatoryResearchResult,
    StartupProfileInput,
    VFSArtifactPath,
    WorkflowPhase,
    validate_handoff,
)
from app.agents.controls import (
    AgentErrorEnvelope,
    CircuitBreaker,
    ExecutionBudgetTracker,
    ExecutionControlConfig,
    IdempotencyRegistry,
)
from app.agents.subagents import (
    execute_banking_readiness,
    execute_compliance_auditor,
    execute_form_automation,
    execute_licensing_strategist,
    execute_regulatory_researcher,
)
from app.agents.vfs import (
    build_vfs_file_entry,
    compute_artifact_manifest,
    extract_plain_vfs_snapshot,
)
from app.core.config import Settings
from app.core.logging import redact_sensitive_value
from app.guardrails.nemo_adapter import enforce_non_bypassable_hitl_gate
from app.guardrails.port import GuardrailsPort
from app.observability.langfuse_client import LangfuseObservabilityService, ObservationType


def _merge_files(left: dict[str, Any] | None, right: dict[str, Any] | None) -> dict[str, Any]:
    """Dictionary-merge reducer preserving untouched VFS workspace files across graph nodes."""
    merged = dict(left or {})
    if right:
        merged.update(right)
    return merged


class SetupWorkflowState(TypedDict, total=False):
    """Typed LangGraph state persisted via AsyncPostgresSaver per tenant/workflow."""

    tenant_id: str
    workflow_id: str
    session_id: str
    user_id: str
    phase: str
    step_count: int
    audit_revision_count: int
    cancelled: bool
    raw_intake: dict[str, Any]
    memory_context: dict[str, Any]
    startup_profile: dict[str, Any] | None
    missing_fields: list[str]
    initial_licensing: dict[str, Any] | None
    regulatory_research: dict[str, Any] | None
    licensing_recommendation: dict[str, Any] | None
    hitl_gate_1: dict[str, Any] | None
    registration_payload: dict[str, Any] | None
    banking_readiness: dict[str, Any] | None
    audit_report: dict[str, Any] | None
    hitl_gate_2: dict[str, Any] | None
    handoffs: Annotated[list[dict[str, Any]], operator.add]
    files: Annotated[dict[str, Any], _merge_files]
    artifact_manifest: list[dict[str, str]]
    error: dict[str, Any] | None


def _emit_custom_event(
    *,
    event_type: str,
    phase: WorkflowPhase,
    agent_name: AgentName | str,
    task_description: str,
    status: str,
    progress_summary: str,
    artifact_path: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Emit typed, PII-scrubbed, chain-of-thought-free progress events via LangGraph writer."""
    try:
        writer = get_stream_writer()
    except RuntimeError:
        return
    if writer is None:
        return

    payload = {
        "event_type": event_type,
        "phase": phase.value,
        "agent_name": str(agent_name),
        "task_description": task_description,
        "status": status,
        "progress_summary": str(redact_sensitive_value(progress_summary)),
        "artifact_path": artifact_path,
        "metadata": redact_sensitive_value(metadata or {}),
    }
    writer(payload)


def _advance_step(state: SetupWorkflowState, controls: ExecutionControlConfig, label: str) -> int:
    tracker = ExecutionBudgetTracker(controls)
    tracker.steps_taken = int(state.get("step_count", 0))
    return tracker.increment_step(label)


def build_setup_workflow_graph(
    *,
    settings: Settings,
    controls: ExecutionControlConfig | None = None,
    circuit_breaker: CircuitBreaker | None = None,
    idempotency: IdempotencyRegistry | None = None,
    guardrails: GuardrailsPort | None = None,
    observability: LangfuseObservabilityService | None = None,
    checkpointer: Any | None = None,
) -> CompiledStateGraph[Any, Any, Any, Any]:
    """Compile the durable dual-gate Dubai BizNavigator LangGraph workflow."""
    cfg = controls or ExecutionControlConfig(
        max_execution_steps=settings.AGENT_MAX_RECURSION_LIMIT,
        tool_timeout_seconds=min(settings.AGENT_WORKFLOW_TIMEOUT_SECONDS, 25.0),
    )
    breaker = circuit_breaker or CircuitBreaker(
        name="uae_regulatory_portal",
        failure_threshold=cfg.circuit_failure_threshold,
        reset_timeout_seconds=cfg.circuit_reset_seconds,
    )
    idem = idempotency or IdempotencyRegistry()

    def _span(
        name: str,
        *,
        as_type: ObservationType = "span",
        state_ref: SetupWorkflowState | None = None,
    ) -> Any:
        if observability is None:
            return nullcontext()
        meta = (
            {
                "tenant_id": str(state_ref.get("tenant_id", "")),
                "organization_id": str(state_ref.get("tenant_id", "")),
                "workflow_id": str(state_ref.get("workflow_id", "")),
                "session_id": str(state_ref.get("session_id", "")),
                "agent_name": name,
            }
            if state_ref is not None
            else {"agent_name": name}
        )
        return observability.observe_component(name=name, as_type=as_type, metadata=meta)

    async def node_user_intake(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.USER_INTAKE.value)
        _emit_custom_event(
            event_type="workflow_status",
            phase=WorkflowPhase.USER_INTAKE,
            agent_name=AgentName.ROOT_ORCHESTRATOR,
            task_description="Collect and normalize startup setup intake payload",
            status="started",
            progress_summary="Collecting startup formation parameters for Dubai setup workflow.",
        )
        raw = dict(state.get("raw_intake") or {})
        _emit_custom_event(
            event_type="workflow_status",
            phase=WorkflowPhase.USER_INTAKE,
            agent_name=AgentName.ROOT_ORCHESTRATOR,
            task_description="Startup intake captured",
            status="completed",
            progress_summary="Startup intake structured for schema validation.",
        )
        return {
            "phase": WorkflowPhase.USER_INTAKE.value,
            "step_count": step,
            "raw_intake": raw,
        }

    async def node_profile_validation(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.PROFILE_VALIDATION.value)
        raw = dict(state.get("raw_intake") or {})
        missing: list[str] = []
        if not str(raw.get("company_name", "")).strip():
            missing.append("company_name")
        if not str(raw.get("industry_sector", "")).strip():
            missing.append("industry_sector")

        # Request user clarification via interrupt if mandatory identity fields are missing
        if missing:
            _emit_custom_event(
                event_type="validation_result",
                phase=WorkflowPhase.PROFILE_VALIDATION,
                agent_name=AgentName.ROOT_ORCHESTRATOR,
                task_description="Request missing startup profile inputs",
                status="awaiting_clarification",
                progress_summary=f"Missing required startup profile fields: {', '.join(missing)}",
                metadata={"missing_fields": missing},
            )
            clarification = interrupt(
                {
                    "type": "profile_clarification",
                    "missing_fields": missing,
                    "message": "Please provide missing required startup profile fields.",
                }
            )
            if isinstance(clarification, dict):
                raw.update(clarification)

        safe_intake = redact_sensitive_value(
            {
                "company_name": str(raw.get("company_name", "Sample Venture")).strip(),
                "industry_sector": str(raw.get("industry_sector", "B2B SaaS")).strip(),
                "revenue_model": str(raw.get("revenue_model", "Subscription SaaS")).strip(),
                "uae_local_trade": bool(raw.get("uae_local_trade", False)),
                "visa_quota_needed": int(raw.get("visa_quota_needed", 2)),
                "office_preference": str(raw.get("office_preference", "flexi_desk")),
                "capital_aed": float(raw.get("capital_aed", 50_000.0)),
                "business_description": str(raw.get("business_description", "")),
                "founders": raw.get("founders", []),
                "preferred_bank_tier": str(raw.get("preferred_bank_tier", "digital")),
                "is_sample_demo": bool(raw.get("is_sample_demo", False)),
                "missing_fields": [],
            }
        )
        profile = StartupProfileInput.model_validate(safe_intake)
        profile_json = profile.model_dump_json(indent=2)
        _emit_custom_event(
            event_type="validation_result",
            phase=WorkflowPhase.PROFILE_VALIDATION,
            agent_name=AgentName.ROOT_ORCHESTRATOR,
            task_description="Validate StartupProfile and persist VFS profile",
            status="completed",
            progress_summary=f"Validated startup profile for '{profile.company_name}'.",
            artifact_path=VFSArtifactPath.STARTUP_PROFILE.value,
        )
        return {
            "phase": WorkflowPhase.PROFILE_VALIDATION.value,
            "step_count": step,
            "startup_profile": profile.model_dump(mode="json"),
            "missing_fields": [],
            "files": {
                VFSArtifactPath.STARTUP_PROFILE.value: build_vfs_file_entry(profile_json),
            },
        }

    async def node_parallel_licensing_and_research(state: SetupWorkflowState) -> dict[str, Any]:
        """Run independent Licensing Analysis + Official Portal Research concurrently."""
        step = _advance_step(state, cfg, WorkflowPhase.LICENSING_ANALYSIS.value)
        step = _advance_step(
            {**state, "step_count": step}, cfg, WorkflowPhase.REGULATORY_RESEARCH.value
        )
        profile = StartupProfileInput.model_validate(state["startup_profile"])
        tenant_id = str(state["tenant_id"])
        workflow_id = str(state["workflow_id"])

        strat_in, strat_handoff = validate_handoff(
            from_agent=AgentName.ROOT_ORCHESTRATOR,
            to_agent=AgentName.LICENSING_STRATEGIST,
            payload=profile,
            target_model=LicensingStrategistInput,
            target_data={
                "tenant_id": tenant_id,
                "workflow_id": workflow_id,
                "startup_profile": profile.model_dump(mode="json"),
                "regulatory_context": [],
            },
            vfs_artifacts=[VFSArtifactPath.STARTUP_PROFILE.value],
        )
        reg_in, reg_handoff = validate_handoff(
            from_agent=AgentName.ROOT_ORCHESTRATOR,
            to_agent=AgentName.REGULATORY_RESEARCHER,
            payload=profile,
            target_model=RegulatoryResearchInput,
            target_data={
                "tenant_id": tenant_id,
                "workflow_id": workflow_id,
                "business_sector": profile.industry_sector,
                "jurisdictions": ["Dubai DET", "Invest in Dubai", "DMCC", "DIFC", "ADGM"],
                "uae_local_trade": profile.uae_local_trade,
                "activity_keywords": [profile.industry_sector, profile.revenue_model],
            },
            vfs_artifacts=[VFSArtifactPath.STARTUP_PROFILE.value],
        )

        _emit_custom_event(
            event_type="agent_progress",
            phase=WorkflowPhase.LICENSING_ANALYSIS,
            agent_name=AgentName.LICENSING_STRATEGIST,
            task_description="Evaluate Mainland DET vs Free Zone pathways in parallel",
            status="started",
            progress_summary="Running licensing strategy analysis concurrently with portal research.",
        )
        _emit_custom_event(
            event_type="agent_progress",
            phase=WorkflowPhase.REGULATORY_RESEARCH,
            agent_name=AgentName.REGULATORY_RESEARCHER,
            task_description="Retrieve official UAE portal citations and tax/UBO obligations",
            status="started",
            progress_summary="Searching official UAE regulatory portals (DET, DMCC, DIFC, ADGM, FTA).",
        )

        with _span("subagents.parallel_licensing_and_research", as_type="agent", state_ref=state):
            strat_task = execute_licensing_strategist(
                LicensingStrategistInput.model_validate(strat_in),
                controls=cfg,
            )
            reg_task = execute_regulatory_researcher(
                RegulatoryResearchInput.model_validate(reg_in),
                settings=settings,
                controls=cfg,
                circuit_breaker=breaker,
            )
            initial_rec, reg_result = await asyncio.gather(strat_task, reg_task)

        # Retrieval Guardrail: treat external web/portal results as untrusted & filter violations
        if guardrails is not None:
            with _span("guardrails.retrieval_check", as_type="guardrail", state_ref=state):
                filtered_citations = []
                extra_rejected = list(reg_result.rejected_urls)
                for cit in reg_result.citations:
                    ret_verdict = await guardrails.validate_retrieval(
                        source_url=cit.url,
                        content=cit.summary,
                        task_topic=profile.industry_sector,
                        context={"tenant_id": tenant_id, "workflow_id": workflow_id},
                    )
                    if ret_verdict.allowed:
                        filtered_citations.append(
                            cit.model_copy(
                                update={"summary": ret_verdict.sanitized_content or cit.summary}
                            )
                        )
                    else:
                        extra_rejected.append(cit.url)
                reg_result = reg_result.model_copy(
                    update={
                        "citations": filtered_citations,
                        "validated_urls": [c.url for c in filtered_citations],
                        "rejected_urls": list(dict.fromkeys(extra_rejected)),
                    }
                )

        _emit_custom_event(
            event_type="tool_status",
            phase=WorkflowPhase.REGULATORY_RESEARCH,
            agent_name=AgentName.REGULATORY_RESEARCHER,
            task_description="Verified UAE portal citations stored",
            status="completed",
            progress_summary=(
                f"Gathered {len(reg_result.citations)} official citations "
                f"(mode={reg_result.evidence_mode})."
            ),
            artifact_path=VFSArtifactPath.REGULATORY_RESEARCH.value,
        )
        return {
            "phase": WorkflowPhase.REGULATORY_RESEARCH.value,
            "step_count": step,
            "initial_licensing": initial_rec.model_dump(mode="json"),
            "regulatory_research": reg_result.model_dump(mode="json"),
            "handoffs": [
                strat_handoff.model_dump(mode="json"),
                reg_handoff.model_dump(mode="json"),
            ],
            "files": {
                VFSArtifactPath.REGULATORY_RESEARCH.value: build_vfs_file_entry(
                    reg_result.model_dump_json(indent=2)
                ),
            },
        }

    async def node_licensing_recommendation(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.LICENSING_RECOMMENDATION.value)
        profile = StartupProfileInput.model_validate(state["startup_profile"])
        reg_res = RegulatoryResearchResult.model_validate(state["regulatory_research"])
        tenant_id = str(state["tenant_id"])
        workflow_id = str(state["workflow_id"])

        grounded_in, handoff = validate_handoff(
            from_agent=AgentName.REGULATORY_RESEARCHER,
            to_agent=AgentName.LICENSING_STRATEGIST,
            payload=reg_res,
            target_model=LicensingStrategistInput,
            target_data={
                "tenant_id": tenant_id,
                "workflow_id": workflow_id,
                "startup_profile": profile.model_dump(mode="json"),
                "regulatory_context": [c.model_dump(mode="json") for c in reg_res.citations],
            },
            vfs_artifacts=[
                VFSArtifactPath.STARTUP_PROFILE.value,
                VFSArtifactPath.REGULATORY_RESEARCH.value,
            ],
        )
        with _span(AgentName.LICENSING_STRATEGIST.value, as_type="agent", state_ref=state):
            final_rec = await execute_licensing_strategist(
                LicensingStrategistInput.model_validate(grounded_in),
                controls=cfg,
            )
        _emit_custom_event(
            event_type="agent_progress",
            phase=WorkflowPhase.LICENSING_RECOMMENDATION,
            agent_name=AgentName.LICENSING_STRATEGIST,
            task_description="Synthesize grounded Mainland vs Free Zone licensing matrix",
            status="completed",
            progress_summary=(
                f"Recommended {final_rec.recommended_pathway} ({final_rec.recommended_authority})."
            ),
            artifact_path=VFSArtifactPath.LICENSING_MATRIX.value,
        )
        return {
            "phase": WorkflowPhase.LICENSING_RECOMMENDATION.value,
            "step_count": step,
            "licensing_recommendation": final_rec.model_dump(mode="json"),
            "handoffs": [handoff.model_dump(mode="json")],
            "files": {
                VFSArtifactPath.LICENSING_MATRIX.value: build_vfs_file_entry(
                    final_rec.markdown_matrix
                ),
            },
        }

    async def node_hitl_gate_1(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.HITL_GATE_1.value)
        rec = LicensingRecommendation.model_validate(state["licensing_recommendation"])
        gate_id = f"gate1_{uuid.uuid4().hex[:8]}"

        _emit_custom_event(
            event_type="agent_progress",
            phase=WorkflowPhase.HITL_GATE_1,
            agent_name=AgentName.ROOT_ORCHESTRATOR,
            task_description="HITL Gate 1: Preparing Jurisdiction Lock Approval",
            status="awaiting_hitl",
            progress_summary=(
                f"Prepared Gate 1 jurisdiction comparison ({rec.recommended_pathway} / "
                f"{rec.recommended_authority})."
            ),
            artifact_path=VFSArtifactPath.LICENSING_MATRIX.value,
        )
        raw_resume = interrupt(
            {
                "gate_id": gate_id,
                "gate_type": "jurisdiction_lock",
                "recommended_pathway": rec.recommended_pathway,
                "recommended_authority": rec.recommended_authority,
                "comparison_count": len(rec.comparison_matrix),
                "vfs_artifact": VFSArtifactPath.LICENSING_MATRIX.value,
            }
        )
        decision = HITLDecisionPayload.model_validate(raw_resume)
        if decision.decision == "reject":
            return {
                "phase": WorkflowPhase.CANCELLED.value,
                "step_count": step,
                "cancelled": True,
                "hitl_gate_1": decision.model_dump(mode="json"),
            }
        if decision.decision == "approve" and not decision.authorized_by_user:
            return {
                "phase": WorkflowPhase.FAILED.value,
                "step_count": step,
                "error": AgentErrorEnvelope(
                    code="HITL_AUTHORIZATION_REQUIRED",
                    message="Gate 1 approval requires authorized_by_user=True.",
                    agent_name=AgentName.ROOT_ORCHESTRATOR.value,
                    phase=WorkflowPhase.HITL_GATE_1.value,
                    step_count=step,
                ).model_dump(mode="json"),
            }
        return {
            "phase": WorkflowPhase.HITL_GATE_1.value,
            "step_count": step,
            "hitl_gate_1": decision.model_dump(mode="json"),
        }

    async def node_form_preparation(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.FORM_PREPARATION.value)
        profile = StartupProfileInput.model_validate(state["startup_profile"])
        rec = LicensingRecommendation.model_validate(state["licensing_recommendation"])
        reg_res = RegulatoryResearchResult.model_validate(state["regulatory_research"])
        gate1 = HITLDecisionPayload.model_validate(state["hitl_gate_1"])

        selected_pathway = gate1.selected_pathway or rec.recommended_pathway
        selected_authority = gate1.selected_authority or rec.recommended_authority

        if guardrails is not None:
            tool_verdict = await guardrails.validate_tool_call(
                AgentName.FORM_AUTOMATION_AGENT.value,
                "write_file",
                {
                    "path": VFSArtifactPath.REGISTRATION_PAYLOAD.value,
                    "tenant_id": str(state["tenant_id"]),
                },
                context={
                    "tenant_id": str(state["tenant_id"]),
                    "hitl_gate_1_approved": (
                        gate1.decision == "approve" and gate1.authorized_by_user
                    ),
                },
            )
            if not tool_verdict.allowed:
                return {
                    "phase": WorkflowPhase.FAILED.value,
                    "step_count": step,
                    "error": AgentErrorEnvelope(
                        code="GUARDRAIL_TOOL_BLOCKED",
                        message=tool_verdict.reason,
                        agent_name=AgentName.FORM_AUTOMATION_AGENT.value,
                        phase=WorkflowPhase.FORM_PREPARATION.value,
                        step_count=step,
                    ).model_dump(mode="json"),
                }

        form_in, handoff = validate_handoff(
            from_agent=AgentName.ROOT_ORCHESTRATOR,
            to_agent=AgentName.FORM_AUTOMATION_AGENT,
            payload=gate1,
            target_model=FormAutomationInput,
            target_data={
                "tenant_id": str(state["tenant_id"]),
                "workflow_id": str(state["workflow_id"]),
                "startup_profile": profile.model_dump(mode="json"),
                "locked_recommendation": rec.model_dump(mode="json"),
                "selected_pathway": selected_pathway,
                "selected_authority": selected_authority,
                "regulatory_research": reg_res.model_dump(mode="json"),
                "hitl_gate_1_approved": (gate1.decision == "approve" and gate1.authorized_by_user),
            },
            vfs_artifacts=[
                VFSArtifactPath.STARTUP_PROFILE.value,
                VFSArtifactPath.LICENSING_MATRIX.value,
            ],
            requires_hitl_gate="gate_2_submission_signoff",
        )
        with _span(AgentName.FORM_AUTOMATION_AGENT.value, as_type="agent", state_ref=state):
            payload = await execute_form_automation(
                FormAutomationInput.model_validate(form_in),
                controls=cfg,
            )
        _emit_custom_event(
            event_type="agent_progress",
            phase=WorkflowPhase.FORM_PREPARATION,
            agent_name=AgentName.FORM_AUTOMATION_AGENT,
            task_description="Draft HITL-gated corporate registration payload",
            status="completed",
            progress_summary=(
                f"Drafted {payload.entity_legal_form} payload with {len(payload.trade_name_candidates)} "
                f"trade name candidates (hitl_approved={payload.hitl_approved})."
            ),
            artifact_path=VFSArtifactPath.REGISTRATION_PAYLOAD.value,
        )
        return {
            "phase": WorkflowPhase.FORM_PREPARATION.value,
            "step_count": step,
            "registration_payload": payload.model_dump(mode="json"),
            "handoffs": [handoff.model_dump(mode="json")],
            "files": {
                VFSArtifactPath.REGISTRATION_PAYLOAD.value: build_vfs_file_entry(
                    payload.model_dump_json(indent=2)
                ),
            },
        }

    async def node_banking_readiness(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.BANKING_READINESS.value)
        profile = StartupProfileInput.model_validate(state["startup_profile"])
        reg_payload = RegistrationPayload.model_validate(state["registration_payload"])
        reg_res = RegulatoryResearchResult.model_validate(state["regulatory_research"])

        bank_in, handoff = validate_handoff(
            from_agent=AgentName.FORM_AUTOMATION_AGENT,
            to_agent=AgentName.BANKING_READINESS_AGENT,
            payload=reg_payload,
            target_model=BankingReadinessInput,
            target_data={
                "tenant_id": str(state["tenant_id"]),
                "workflow_id": str(state["workflow_id"]),
                "startup_profile": profile.model_dump(mode="json"),
                "registration_payload": reg_payload.model_dump(mode="json"),
                "regulatory_research": reg_res.model_dump(mode="json"),
            },
            vfs_artifacts=[VFSArtifactPath.REGISTRATION_PAYLOAD.value],
        )
        with _span(AgentName.BANKING_READINESS_AGENT.value, as_type="agent", state_ref=state):
            pkg = await execute_banking_readiness(
                BankingReadinessInput.model_validate(bank_in),
                controls=cfg,
            )
        _emit_custom_event(
            event_type="agent_progress",
            phase=WorkflowPhase.BANKING_READINESS,
            agent_name=AgentName.BANKING_READINESS_AGENT,
            task_description="Prepare business plan, projections & KYC/KYB checklist",
            status="completed",
            progress_summary=(
                f"Generated bank-ready dossier (readiness_score={pkg.readiness_score}/100)."
            ),
            artifact_path=VFSArtifactPath.BUSINESS_PLAN.value,
        )
        return {
            "phase": WorkflowPhase.BANKING_READINESS.value,
            "step_count": step,
            "banking_readiness": pkg.model_dump(mode="json"),
            "handoffs": [handoff.model_dump(mode="json")],
            "files": {
                VFSArtifactPath.BUSINESS_PLAN.value: build_vfs_file_entry(
                    pkg.business_plan_markdown
                ),
                VFSArtifactPath.COMPLIANCE_CHECKLIST.value: build_vfs_file_entry(
                    pkg.compliance_checklist_markdown
                ),
                VFSArtifactPath.BANKING_READINESS.value: build_vfs_file_entry(
                    pkg.model_dump_json(indent=2)
                ),
            },
        }

    async def node_compliance_audit(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.COMPLIANCE_AUDIT.value)
        rec = LicensingRecommendation.model_validate(state["licensing_recommendation"])
        reg_res = RegulatoryResearchResult.model_validate(state["regulatory_research"])
        reg_payload = RegistrationPayload.model_validate(state["registration_payload"])
        bank_pkg = BankingReadinessPackage.model_validate(state["banking_readiness"])
        snapshot = extract_plain_vfs_snapshot(dict(state.get("files") or {}))

        audit_in, handoff = validate_handoff(
            from_agent=AgentName.BANKING_READINESS_AGENT,
            to_agent=AgentName.COMPLIANCE_AUDITOR,
            payload=bank_pkg,
            target_model=ComplianceAuditInput,
            target_data={
                "tenant_id": str(state["tenant_id"]),
                "workflow_id": str(state["workflow_id"]),
                "licensing_recommendation": rec.model_dump(mode="json"),
                "regulatory_research": reg_res.model_dump(mode="json"),
                "registration_payload": reg_payload.model_dump(mode="json"),
                "banking_package": bank_pkg.model_dump(mode="json"),
                "vfs_snapshot": snapshot,
            },
            vfs_artifacts=list(snapshot.keys()),
        )
        with _span(AgentName.COMPLIANCE_AUDITOR.value, as_type="agent", state_ref=state):
            audit = await execute_compliance_auditor(
                ComplianceAuditInput.model_validate(audit_in),
                controls=cfg,
            )
        # Output Guardrail across Markdown & structured artifacts before Gate 2
        if guardrails is not None:
            for artifact_path in (
                VFSArtifactPath.LICENSING_MATRIX.value,
                VFSArtifactPath.BUSINESS_PLAN.value,
                VFSArtifactPath.COMPLIANCE_CHECKLIST.value,
            ):
                art_text = snapshot.get(artifact_path, "")
                if art_text:
                    out_verdict = await guardrails.validate_output(
                        AgentName.COMPLIANCE_AUDITOR.value,
                        art_text,
                        context={
                            "tenant_id": str(state["tenant_id"]),
                            "workspace_id": (state.get("raw_intake") or {}).get("workspace_id"),
                            "require_citations": artifact_path
                            != VFSArtifactPath.BUSINESS_PLAN.value,
                        },
                    )
                    if not out_verdict.allowed:
                        audit = audit.model_copy(
                            update={
                                "verdict": "REJECTED",
                                "quality_score": min(audit.quality_score, 40.0),
                                "unsupported_claims_detected": list(
                                    dict.fromkeys(
                                        [
                                            *audit.unsupported_claims_detected,
                                            *out_verdict.violations,
                                        ]
                                    )
                                ),
                            }
                        )
        revisions = int(state.get("audit_revision_count", 0))
        if audit.verdict != "APPROVED":
            revisions += 1

        _emit_custom_event(
            event_type="validation_result",
            phase=WorkflowPhase.COMPLIANCE_AUDIT,
            agent_name=AgentName.COMPLIANCE_AUDITOR,
            task_description="Read-only compliance, citation & PII redaction audit",
            status=audit.verdict.lower(),
            progress_summary=(
                f"Compliance audit completed: verdict={audit.verdict}, score={audit.quality_score}/100."
            ),
            artifact_path=VFSArtifactPath.AUDIT_REPORT.value,
            metadata={"findings_count": len(audit.findings)},
        )
        return {
            "phase": WorkflowPhase.COMPLIANCE_AUDIT.value,
            "step_count": step,
            "audit_revision_count": revisions,
            "audit_report": audit.model_dump(mode="json"),
            "handoffs": [handoff.model_dump(mode="json")],
            "files": {
                VFSArtifactPath.AUDIT_REPORT.value: build_vfs_file_entry(
                    audit.model_dump_json(indent=2)
                ),
            },
        }

    async def node_hitl_gate_2(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.HITL_GATE_2.value)
        audit = ComplianceAuditResult.model_validate(state["audit_report"])
        reg_payload = RegistrationPayload.model_validate(state["registration_payload"])
        gate_id = f"gate2_{uuid.uuid4().hex[:8]}"

        _emit_custom_event(
            event_type="agent_progress",
            phase=WorkflowPhase.HITL_GATE_2,
            agent_name=AgentName.ROOT_ORCHESTRATOR,
            task_description="HITL Gate 2: Preparing Pre-Submission & Banking Sign-Off",
            status="awaiting_hitl",
            progress_summary=(
                f"Audit {audit.verdict} ({audit.quality_score}/100). Prepared Gate 2 sign-off "
                f"for {reg_payload.target_authority}."
            ),
            artifact_path=VFSArtifactPath.REGISTRATION_PAYLOAD.value,
        )
        raw_resume = interrupt(
            {
                "gate_id": gate_id,
                "gate_type": "submission_signoff",
                "target_authority": reg_payload.target_authority,
                "audit_verdict": audit.verdict,
                "vfs_artifacts": [
                    VFSArtifactPath.REGISTRATION_PAYLOAD.value,
                    VFSArtifactPath.BUSINESS_PLAN.value,
                    VFSArtifactPath.BANKING_READINESS.value,
                    VFSArtifactPath.AUDIT_REPORT.value,
                ],
            }
        )
        decision = HITLDecisionPayload.model_validate(raw_resume)
        if decision.decision == "reject":
            return {
                "phase": WorkflowPhase.CANCELLED.value,
                "step_count": step,
                "cancelled": True,
                "hitl_gate_2": decision.model_dump(mode="json"),
            }
        if decision.decision == "approve" and not decision.authorized_by_user:
            return {
                "phase": WorkflowPhase.FAILED.value,
                "step_count": step,
                "error": AgentErrorEnvelope(
                    code="HITL_AUTHORIZATION_REQUIRED",
                    message="Gate 2 sign-off requires authorized_by_user=True.",
                    agent_name=AgentName.ROOT_ORCHESTRATOR.value,
                    phase=WorkflowPhase.HITL_GATE_2.value,
                    step_count=step,
                ).model_dump(mode="json"),
            }
        return {
            "phase": WorkflowPhase.HITL_GATE_2.value,
            "step_count": step,
            "hitl_gate_2": decision.model_dump(mode="json"),
        }

    async def node_final_artifact_generation(state: SetupWorkflowState) -> dict[str, Any]:
        step = _advance_step(state, cfg, WorkflowPhase.FINAL_ARTIFACT_GENERATION.value)
        reg_payload = RegistrationPayload.model_validate(state["registration_payload"])
        bank_pkg = BankingReadinessPackage.model_validate(state["banking_readiness"])
        gate1 = HITLDecisionPayload.model_validate(state["hitl_gate_1"])
        gate2 = HITLDecisionPayload.model_validate(state["hitl_gate_2"])

        enforce_non_bypassable_hitl_gate(
            action_name="finalize_hitl_artifacts",
            gate_1_approved=(gate1.decision == "approve" and gate1.authorized_by_user),
            gate_2_approved=(gate2.decision == "approve" and gate2.authorized_by_user),
            explicit_user_flag=gate2.authorized_by_user,
        )

        idem_key = idem.build_key(
            tenant_id=str(state["tenant_id"]),
            workflow_id=str(state["workflow_id"]),
            action="finalize_hitl_artifacts",
            payload={"gate_id": gate2.gate_id},
        )

        async def _finalize() -> tuple[dict[str, Any], dict[str, Any]]:
            updated_reg = reg_payload.model_copy(update={"hitl_approved": True})
            updated_bank = bank_pkg.model_copy(update={"hitl_approved": True})
            return updated_reg.model_dump(mode="json"), updated_bank.model_dump(mode="json")

        with _span("artifact_finalization", as_type="span", state_ref=state):
            final_reg_dict, final_bank_dict = await idem.execute_once(key=idem_key, fn=_finalize)
        updated_files = _merge_files(
            state.get("files"),
            {
                VFSArtifactPath.REGISTRATION_PAYLOAD.value: build_vfs_file_entry(
                    json.dumps(final_reg_dict, indent=2)
                ),
                VFSArtifactPath.BANKING_READINESS.value: build_vfs_file_entry(
                    json.dumps(final_bank_dict, indent=2)
                ),
            },
        )
        manifest = compute_artifact_manifest(updated_files)
        _emit_custom_event(
            event_type="stream_complete",
            phase=WorkflowPhase.COMPLETED,
            agent_name=AgentName.ROOT_ORCHESTRATOR,
            task_description="Assemble verified workspace artifacts after Gate 2 approval",
            status="completed",
            progress_summary=(
                f"Setup workflow completed with {len(manifest)} verified VFS workspace artifacts."
            ),
            metadata={"artifact_count": len(manifest), "idempotency_key": idem_key},
        )
        return {
            "phase": WorkflowPhase.COMPLETED.value,
            "step_count": step,
            "registration_payload": final_reg_dict,
            "banking_readiness": final_bank_dict,
            "files": updated_files,
            "artifact_manifest": manifest,
        }

    def _route_after_gate_1(
        state: SetupWorkflowState,
    ) -> Literal["form_preparation", "licensing_recommendation", "__end__"]:
        if state.get("cancelled") or state.get("phase") == WorkflowPhase.FAILED.value:
            return "__end__"
        gate1 = state.get("hitl_gate_1") or {}
        if gate1.get("decision") == "request_edits":
            return "licensing_recommendation"
        return "form_preparation"

    def _route_after_audit(
        state: SetupWorkflowState,
    ) -> Literal["hitl_gate_2", "form_preparation", "__end__"]:
        audit = state.get("audit_report") or {}
        verdict = audit.get("verdict")
        if verdict == "APPROVED":
            return "hitl_gate_2"
        revisions = int(state.get("audit_revision_count", 0))
        if verdict == "CHANGES_REQUIRED" and revisions <= cfg.max_audit_revisions:
            return "form_preparation"
        return "__end__"

    def _route_after_gate_2(
        state: SetupWorkflowState,
    ) -> Literal["final_artifact_generation", "form_preparation", "__end__"]:
        if state.get("cancelled") or state.get("phase") == WorkflowPhase.FAILED.value:
            return "__end__"
        gate2 = state.get("hitl_gate_2") or {}
        if gate2.get("decision") == "request_edits":
            return "form_preparation"
        return "final_artifact_generation"

    graph: StateGraph[Any] = StateGraph(SetupWorkflowState)
    graph.add_node("user_intake", node_user_intake)
    graph.add_node("profile_validation", node_profile_validation)
    graph.add_node("licensing_and_research", node_parallel_licensing_and_research)
    graph.add_node("licensing_recommendation", node_licensing_recommendation)
    graph.add_node("hitl_gate_1", node_hitl_gate_1)
    graph.add_node("form_preparation", node_form_preparation)
    graph.add_node("banking_readiness", node_banking_readiness)
    graph.add_node("compliance_audit", node_compliance_audit)
    graph.add_node("hitl_gate_2", node_hitl_gate_2)
    graph.add_node("final_artifact_generation", node_final_artifact_generation)

    graph.add_edge(START, "user_intake")
    graph.add_edge("user_intake", "profile_validation")
    graph.add_edge("profile_validation", "licensing_and_research")
    graph.add_edge("licensing_and_research", "licensing_recommendation")
    graph.add_edge("licensing_recommendation", "hitl_gate_1")
    graph.add_conditional_edges(
        "hitl_gate_1",
        _route_after_gate_1,
        {
            "form_preparation": "form_preparation",
            "licensing_recommendation": "licensing_recommendation",
            "__end__": END,
        },
    )
    graph.add_edge("form_preparation", "banking_readiness")
    graph.add_edge("banking_readiness", "compliance_audit")
    graph.add_conditional_edges(
        "compliance_audit",
        _route_after_audit,
        {
            "hitl_gate_2": "hitl_gate_2",
            "form_preparation": "form_preparation",
            "__end__": END,
        },
    )
    graph.add_conditional_edges(
        "hitl_gate_2",
        _route_after_gate_2,
        {
            "final_artifact_generation": "final_artifact_generation",
            "form_preparation": "form_preparation",
            "__end__": END,
        },
    )
    graph.add_edge("final_artifact_generation", END)

    return graph.compile(checkpointer=checkpointer)
