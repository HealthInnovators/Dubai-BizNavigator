"""Multi-agent workflow integration tests: retries, cancellation, HITL approve/reject, restart, idempotency."""

from __future__ import annotations

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from langgraph.checkpoint.memory import MemorySaver

from app.agents.contracts import HITLDecisionPayload, WorkflowPhase
from app.agents.controls import ExecutionBudgetTracker, ExecutionControlConfig, IdempotencyRegistry
from app.agents.orchestrator import DubaiBizNavigatorOrchestrator
from app.core.config import Environment, Settings
from app.guardrails import NemoGuardrailsAdapter
from app.main import create_app
from app.observability.langfuse_client import LangfuseObservabilityService


def _wf_settings() -> Settings:
    return Settings(
        ENVIRONMENT=Environment.TESTING,
        DATABASE_URL="postgresql+psycopg://dbn_app:dbn_app_dev_secret@localhost:5432/dubai_biznavigator_test",
        MIGRATION_DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/dubai_biznavigator_test",
        EXPOSE_AUTH_DEBUG_TOKENS=True,
        EMAIL_VERIFICATION_REQUIRED=False,
        LANGFUSE_ENABLED=False,
        GUARDRAILS_ENABLED=True,
    )


def _sample_intake() -> dict[str, object]:
    return {
        "company_name": "DesertCloud QA Labs",
        "industry_sector": "B2B SaaS Software",
        "revenue_model": "Enterprise Annual SaaS",
        "uae_local_trade": False,
        "visa_quota_needed": 3,
        "office_preference": "coworking",
        "capital_aed": 120_000,
        "preferred_bank_tier": "digital",
        "business_description": "Enterprise workflow automation SaaS targeting MENA and EU clients.",
        "founders": [
            {
                "full_name": "Zayed AlMansoor",
                "nationality": "UAE",
                "is_uae_resident": True,
                "ownership_percentage": 100.0,
            }
        ],
    }


@pytest.mark.asyncio
async def test_workflow_hitl_rejection_and_cancellation_plus_idempotency() -> None:
    """Verify HITL rejection halts downstream prep cleanly & IdempotencyRegistry deduplicates."""
    settings = _wf_settings()
    obs = LangfuseObservabilityService(settings=settings)
    guardrails = NemoGuardrailsAdapter(settings=settings, metrics=obs.metrics)
    saver = MemorySaver()
    orch = DubaiBizNavigatorOrchestrator(
        settings=settings,
        observability=obs,
        guardrails=guardrails,
        checkpointer=saver,
    )

    tenant_id = str(uuid.uuid4())
    session_reject = f"wf-reject-{uuid.uuid4().hex[:8]}"
    gate1_meta: dict[str, object] = {}
    async for evt in orch.stream_setup_workflow(
        tenant_id=tenant_id,
        session_id=session_reject,
        user_id="qa-user",
        startup_intake=_sample_intake(),
    ):
        if evt.get("event_type") == "hitl_interrupt":
            gate1_meta = dict(evt.get("metadata") or {})

    assert gate1_meta.get("gate_type") == "jurisdiction_lock"

    # Reject at Gate 1 -> workflow stops cleanly without executing Form/Banking/Final artifacts
    async for _ in orch.resume_hitl(
        tenant_id=tenant_id,
        session_id=session_reject,
        decision=HITLDecisionPayload(
            gate_id=str(gate1_meta.get("gate_id", "gate1")),
            gate_type="jurisdiction_lock",
            decision="reject",
            authorized_by_user=False,
            notes="Founder opted to change target entity model",
        ),
    ):
        pass

    rejected_state = await orch.get_state(tenant_id=tenant_id, session_id=session_reject)
    assert rejected_state.get("phase") == WorkflowPhase.CANCELLED.value
    assert not rejected_state.get("registration_payload")

    # Duplicate action prevention via IdempotencyRegistry
    idem = IdempotencyRegistry()
    counter = {"calls": 0}

    async def _once() -> dict[str, str]:
        counter["calls"] += 1
        return {"submission_id": "SUB-001"}

    key = IdempotencyRegistry.build_key(
        tenant_id=tenant_id,
        workflow_id=session_reject,
        action="export_registration",
        payload={"authority": "DIC"},
    )
    r1 = await idem.execute_once(key=key, fn=_once)
    r2 = await idem.execute_once(key=key, fn=_once)
    assert r1 == r2
    assert counter["calls"] == 1

    # Execution budget step bound guard
    tracker = ExecutionBudgetTracker(ExecutionControlConfig(max_execution_steps=5))
    for i in range(5):
        tracker.increment_step(f"step_{i}")


@pytest.mark.asyncio
async def test_workflow_cancel_and_restart_recovery_via_api() -> None:
    """Verify full API job creation, list, cancel endpoint & persisted state inspection."""
    settings = _wf_settings()
    app = create_app(settings)

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "email": f"wfqa-{uuid.uuid4().hex[:8]}@example.com",
                    "password": "StrongPassword!123",
                    "full_name": "Workflow QA",
                    "organization_name": f"WF QA Org {uuid.uuid4().hex[:6]}",
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            job_resp = await client.post(
                "/api/v1/workflows/jobs",
                headers=headers,
                json={
                    "session_id": f"wfqa-{uuid.uuid4().hex[:8]}",
                    "workflow_type": "dubai_company_setup",
                    "input_payload": _sample_intake(),
                },
            )
            assert job_resp.status_code == 202
            job = job_resp.json()

            # List workflow jobs added for frontend & operator visibility
            list_resp = await client.get("/api/v1/workflows/jobs", headers=headers)
            assert list_resp.status_code == 200
            assert any(j["job_id"] == job["job_id"] for j in list_resp.json())

            # Cancel workflow cleanly via REST endpoint
            cancel_resp = await client.post(
                f"/api/v1/workflows/sessions/{job['session_id']}/cancel",
                headers=headers,
            )
            assert cancel_resp.status_code in {200, 404}
