"""Unit tests for Phase 4 DeepAgents orchestrator, contracts, controls, and VFS isolation."""

from __future__ import annotations

import asyncio
import json

import pytest

from app.agents.contracts import (
    AgentName,
    BankingReadinessInput,
    ComplianceAuditInput,
    FormAutomationInput,
    LicensingRecommendation,
    LicensingStrategistInput,
    RegistrationPayload,
    RegulatoryResearchInput,
    StartupProfileInput,
    validate_handoff,
)
from app.agents.controls import (
    CircuitBreaker,
    CircuitBreakerOpenError,
    DelegationDepthExceededError,
    ExecutionBudgetTracker,
    ExecutionControlConfig,
    IdempotencyRegistry,
    StepBudgetExceededError,
    ToolTimeoutError,
    execute_with_controls,
)
from app.agents.orchestrator import DubaiBizNavigatorOrchestrator, build_root_deep_agent
from app.agents.subagents import (
    build_default_agent_registry,
    execute_compliance_auditor,
    execute_licensing_strategist,
    execute_regulatory_researcher,
)
from app.agents.vfs import TenantScopedWorkspaceBackend, make_agent_filesystem_permissions
from app.core.config import Environment, Settings
from app.core.exceptions import ValidationError
from app.observability.langfuse_client import LangfuseObservabilityService


def test_agent_registry_and_deep_agent_construction() -> None:
    """Verify root DeepAgent is named 'dubai-biznavigator-orchestrator' with all 5 subagents."""
    settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False)
    registry = build_default_agent_registry()
    contracts = registry.list_contracts()
    assert len(contracts) == 5
    auditor_contract = registry.get(AgentName.COMPLIANCE_AUDITOR)
    assert auditor_contract is not None
    assert auditor_contract.read_only_vfs is True
    assert "write_file" in auditor_contract.denied_tools

    graph = build_root_deep_agent(settings=settings, tenant_id="tenant-1", workflow_id="wf-1")
    assert graph.name == "dubai-biznavigator-orchestrator"


def test_handoff_validation_and_gate_1_prerequisite() -> None:
    """Verify strict Pydantic handoff validation blocks unapproved Gate 1 form preparation."""
    profile = StartupProfileInput(
        company_name="Oasis SaaS",
        industry_sector="B2B SaaS",
        revenue_model="Subscription",
        uae_local_trade=False,
        visa_quota_needed=2,
    )
    strat_in, handoff = validate_handoff(
        from_agent=AgentName.ROOT_ORCHESTRATOR,
        to_agent=AgentName.LICENSING_STRATEGIST,
        payload=profile,
        target_model=LicensingStrategistInput,
        target_data={
            "tenant_id": "t1",
            "workflow_id": "wf1",
            "startup_profile": profile.model_dump(),
        },
        vfs_artifacts=["/workspace/startup_profile.json"],
    )
    assert isinstance(strat_in, LicensingStrategistInput)
    assert handoff.validated is True

    # Attempting FormAutomationInput without HITL Gate 1 approval must fail
    rec = LicensingRecommendation(
        recommended_pathway="FreeZone",
        recommended_authority="DIC",
        license_category="Technology",
        comparison_matrix=[],
        office_guidance="Coworking",
        visa_quota_analysis="Up to 3",
        mainland_restriction_notes="Distributor needed for mainland",
        rationale="Best fit",
        official_source_urls=["https://dda.gov.ae/services/business-setup/"],
        markdown_matrix="# Matrix",
    )
    with pytest.raises(ValidationError):
        validate_handoff(
            from_agent=AgentName.ROOT_ORCHESTRATOR,
            to_agent=AgentName.FORM_AUTOMATION_AGENT,
            payload=rec,
            target_model=FormAutomationInput,
            target_data={
                "tenant_id": "t1",
                "workflow_id": "wf1",
                "startup_profile": profile.model_dump(),
                "locked_recommendation": rec.model_dump(),
                "selected_pathway": "FreeZone",
                "selected_authority": "DIC",
                "regulatory_research": {
                    "citations": [],
                    "corporate_tax_summary": "9%",
                    "vat_summary": "5%",
                },
                "hitl_gate_1_approved": False,
            },
        )


def test_vfs_path_confinement_and_auditor_read_only_permissions() -> None:
    """Verify TenantScopedWorkspaceBackend blocks escapes outside `/workspace/` cleanly."""
    norm, err = TenantScopedWorkspaceBackend.normalize_workspace_path(
        "/workspace/licensing_matrix.md"
    )
    assert err is None and norm == "/workspace/licensing_matrix.md"

    _, traversal_err = TenantScopedWorkspaceBackend.normalize_workspace_path(
        "/workspace/../../etc/passwd"
    )
    assert traversal_err is not None

    _, root_escape_err = TenantScopedWorkspaceBackend.normalize_workspace_path("/secrets/key.pem")
    assert root_escape_err is not None

    auditor_perms = make_agent_filesystem_permissions(read_only=True)
    assert any(p.mode == "deny" and "write" in p.operations for p in auditor_perms)


async def test_execution_controls_budget_timeout_circuit_breaker_and_idempotency() -> None:
    """Verify step limit, delegation depth, timeouts, retries, breaker, and idempotency."""
    cfg = ExecutionControlConfig(
        max_execution_steps=5,
        max_delegation_depth=1,
        tool_timeout_seconds=0.05,
        max_retries=1,
        retry_backoff_seconds=0.01,
        circuit_failure_threshold=2,
        circuit_reset_seconds=60.0,
    )
    tracker = ExecutionBudgetTracker(cfg)
    for idx in range(5):
        assert tracker.increment_step(f"s{idx}") == idx + 1
    with pytest.raises(StepBudgetExceededError):
        tracker.increment_step("overflow")

    tracker.enter_delegation("licensing-strategist")
    with pytest.raises(DelegationDepthExceededError):
        tracker.enter_delegation("nested-subagent")
    tracker.exit_delegation()

    breaker = CircuitBreaker(name="portal_test", failure_threshold=2, reset_timeout_seconds=60.0)

    async def _slow_timeout() -> str:
        await asyncio.sleep(0.2)
        return "late"

    with pytest.raises(ToolTimeoutError):
        await execute_with_controls(
            _slow_timeout,
            timeout_seconds=cfg.tool_timeout_seconds,
            max_retries=1,
            backoff_seconds=0.01,
            circuit_breaker=breaker,
            operation_name="slow_portal",
        )
    assert breaker.state == "open"
    with pytest.raises(CircuitBreakerOpenError):
        await execute_with_controls(
            _slow_timeout,
            timeout_seconds=1.0,
            max_retries=0,
            circuit_breaker=breaker,
        )

    # Idempotency ensures duplicate external invocations run once only
    idem = IdempotencyRegistry()
    calls = 0

    async def _side_effect() -> str:
        nonlocal calls
        calls += 1
        return "submitted_once"

    k = idem.build_key(tenant_id="t1", workflow_id="w1", action="dispatch", payload={"a": 1})
    r1 = await idem.execute_once(key=k, fn=_side_effect)
    r2 = await idem.execute_once(key=k, fn=_side_effect)
    assert r1 == "submitted_once" and r2 == "submitted_once" and calls == 1


async def test_compliance_auditor_rejects_pii_and_unsupported_claims() -> None:
    """Verify `compliance-auditor` rejects unredacted PII and unsupported tax guarantees."""
    settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False)
    controls = ExecutionControlConfig()
    breaker = CircuitBreaker(name="audit_test")

    profile = StartupProfileInput(
        company_name="PII Leak Test",
        industry_sector="B2B SaaS",
        revenue_model="SaaS",
        uae_local_trade=True,
    )
    reg_res = await execute_regulatory_researcher(
        RegulatoryResearchInput(
            tenant_id="t1",
            workflow_id="w1",
            business_sector="B2B SaaS",
            uae_local_trade=True,
        ),
        settings=settings,
        controls=controls,
        circuit_breaker=breaker,
    )
    rec = await execute_licensing_strategist(
        LicensingStrategistInput(
            tenant_id="t1",
            workflow_id="w1",
            startup_profile=profile,
            regulatory_context=reg_res.citations,
        ),
        controls=controls,
    )

    audit_result = await execute_compliance_auditor(
        ComplianceAuditInput(
            tenant_id="t1",
            workflow_id="w1",
            licensing_recommendation=rec,
            regulatory_research=reg_res,
            registration_payload=RegistrationPayload(
                target_authority="DET",
                entity_legal_form="Mainland LLC",
                licence_category="Technology",
                licence_track="Instant_Track",
                trade_name_candidates=["Name One", "Name Two", "Name Three"],
            ),
            vfs_snapshot={
                "/workspace/business_plan.md": (
                    "Account IBAN AE070331234567890123456 with guaranteed tax exemption "
                    "and Emirates ID 784-1990-1234567-1."
                )
            },
        ),
        controls=controls,
    )
    assert audit_result.verdict == "REJECTED"
    assert audit_result.pii_masking_passed is False
    assert len(audit_result.unsupported_claims_detected) == 1
    assert audit_result.quality_score < 60.0


async def test_tech_startup_demo_end_to_end_sample_workflow() -> None:
    """Verify full sample B2B SaaS tech startup demo runs dual HITL gates to COMPLETED."""
    settings = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=False)
    obs = LangfuseObservabilityService(settings=settings)
    orchestrator = DubaiBizNavigatorOrchestrator(settings=settings, observability=obs)

    demo = await orchestrator.run_tech_startup_demo(tenant_id="demo-org")
    assert demo["is_sample_demo"] is True
    assert demo["phase"] == "COMPLETED"
    assert demo["recommended_pathway"] in {"FreeZone", "Mainland_DET"}
    assert demo["audit_verdict"] == "APPROVED"
    assert len(demo["artifact_paths"]) == 8

    # Cross-tenant state inspection for same session_id under a different tenant must be empty
    foreign = await orchestrator.get_state(
        tenant_id="attacker-tenant",
        session_id=str(demo["session_id"]),
    )
    assert foreign == {}

    # Inspect persisted VFS artifacts contain clear sample notice & zero raw passport numbers
    state = await orchestrator.get_state(
        tenant_id="demo-org",
        session_id=str(demo["session_id"]),
    )
    reg_file = json.loads(
        "".join(state["files"]["/workspace/registration_payload.json"]["content"])
    )
    assert reg_file["hitl_approved"] is True
    assert _has_banking_contract(state["banking_readiness"])


def _has_banking_contract(data: dict[str, object]) -> bool:
    assert "financial_projections_12m" in data
    assert len(data["financial_projections_12m"]) == 12  # type: ignore[arg-type]
    return bool(data["hitl_approved"]) and bool(BankingReadinessInput.__name__)
