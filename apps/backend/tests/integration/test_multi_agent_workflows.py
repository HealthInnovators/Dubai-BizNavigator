"""Integration tests for durable LangGraph dual-HITL workflows, PostgreSQL checkpointing, and APIs."""

from __future__ import annotations

import uuid

from httpx import ASGITransport, AsyncClient

from app.agents.contracts import HITLDecisionPayload, WorkflowPhase
from app.agents.orchestrator import DubaiBizNavigatorOrchestrator
from app.core.config import Settings
from app.main import create_app
from app.observability.langfuse_client import LangfuseObservabilityService
from app.workflows.checkpointer import PostgresCheckpointerManager


async def test_durable_postgres_hitl_pause_restart_and_resumption(
    test_settings: Settings,
) -> None:
    """Verify Gate 1 & Gate 2 pause in PostgreSQL AsyncPostgresSaver and resume across instances."""
    manager = PostgresCheckpointerManager(test_settings)
    obs = LangfuseObservabilityService(settings=test_settings)
    tenant_id = str(uuid.uuid4())
    session_id = f"dur-{uuid.uuid4().hex[:8]}"

    async with manager.open() as checkpointer_1:
        orch_1 = DubaiBizNavigatorOrchestrator(
            settings=test_settings,
            observability=obs,
            checkpointer=checkpointer_1,
        )
        events_1: list[dict[str, object]] = []
        async for evt in orch_1.stream_setup_workflow(
            tenant_id=tenant_id,
            session_id=session_id,
            user_id="user-1",
            startup_intake={
                "company_name": "Emirates Retail Ops",
                "industry_sector": "E-Commerce Retail",
                "revenue_model": "D2C Marketplace",
                "uae_local_trade": True,
                "visa_quota_needed": 4,
                "office_preference": "serviced_office",
                "is_sample_demo": True,
            },
        ):
            events_1.append(evt)

        gate1_evt = next(e for e in events_1 if e.get("event_type") == "hitl_interrupt")
        gate1_meta = dict(gate1_evt["metadata"])  # type: ignore[arg-type]
        assert gate1_meta["gate_type"] == "jurisdiction_lock"
        # Ensure Mainland DET was recommended because uae_local_trade=True
        assert gate1_meta["recommended_pathway"] == "Mainland_DET"
        # Must NOT have private reasoning / chain-of-thought fields
        assert all("reasoning_trace" not in e and "chain_of_thought" not in e for e in events_1)

    # Simulate process restart with a fresh AsyncPostgresSaver + Orchestrator instance
    async with manager.open() as checkpointer_2:
        orch_2 = DubaiBizNavigatorOrchestrator(
            settings=test_settings,
            observability=obs,
            checkpointer=checkpointer_2,
        )
        events_2: list[dict[str, object]] = []
        async for evt in orch_2.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=HITLDecisionPayload(
                gate_id=str(gate1_meta["gate_id"]),
                gate_type="jurisdiction_lock",
                decision="approve",
                authorized_by_user=True,
                selected_pathway="Mainland_DET",
                selected_authority="DET",
            ),
        ):
            events_2.append(evt)

        gate2_evt = next(e for e in events_2 if e.get("event_type") == "hitl_interrupt")
        gate2_meta = dict(gate2_evt["metadata"])  # type: ignore[arg-type]
        assert gate2_meta["gate_type"] == "submission_signoff"

        state_before_gate2 = await orch_2.get_state(tenant_id=tenant_id, session_id=session_id)
        assert state_before_gate2["registration_payload"]["hitl_approved"] is False

        async for _ in orch_2.resume_hitl(
            tenant_id=tenant_id,
            session_id=session_id,
            decision=HITLDecisionPayload(
                gate_id=str(gate2_meta["gate_id"]),
                gate_type="submission_signoff",
                decision="approve",
                authorized_by_user=True,
            ),
        ):
            pass

        completed = await orch_2.get_state(tenant_id=tenant_id, session_id=session_id)
        assert completed["phase"] == WorkflowPhase.COMPLETED.value
        assert completed["registration_payload"]["hitl_approved"] is True
        assert completed["banking_readiness"]["hitl_approved"] is True
        assert len(completed["artifact_manifest"]) == 8


async def test_workflows_api_setup_hitl_cancel_and_demo_endpoints(
    test_settings: Settings,
) -> None:
    """Verify multi-agent workflow SSE, HITL approval, cancellation, and demo API routes."""
    app = create_app(test_settings)
    slug = f"wf-api-{uuid.uuid4().hex[:8]}"

    async with app.router.lifespan_context(app):
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as client:
            reg = await client.post(
                "/api/v1/auth/register",
                json={
                    "organization_name": "Agentic Ventures Dubai",
                    "organization_slug": slug,
                    "email": f"founder@{slug}.ae",
                    "password": "StrongPassword123!",
                    "full_name": "Amina Founder",
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # 1. Run sample B2B SaaS tech startup demo endpoint
            demo_resp = await client.post("/api/v1/workflows/demo", headers=headers)
            assert demo_resp.status_code == 200
            demo_body = demo_resp.json()
            assert demo_body["is_sample_demo"] is True
            assert demo_body["phase"] == "COMPLETED"
            assert len(demo_body["artifact_paths"]) == 8

            # 2. Enqueue async `dubai_company_setup` job + stream SSE up to HITL Gate 1
            session_id = f"api-sess-{uuid.uuid4().hex[:8]}"
            job_resp = await client.post(
                "/api/v1/workflows/jobs",
                headers=headers,
                json={
                    "session_id": session_id,
                    "workflow_type": "dubai_company_setup",
                    "input_payload": {
                        "company_name": "DesertPulse AI",
                        "industry_sector": "B2B SaaS",
                        "revenue_model": "Subscription",
                        "uae_local_trade": False,
                        "visa_quota_needed": 2,
                        "is_sample_demo": True,
                    },
                },
            )
            assert job_resp.status_code == 202
            job_id = job_resp.json()["job_id"]

            sse_resp = await client.get(
                f"/api/v1/workflows/jobs/{job_id}/events",
                headers=headers,
            )
            assert sse_resp.status_code == 200
            assert "hitl_interrupt" in sse_resp.text

            # 3. Inspect state before Gate 1 and cancel cleanly
            state_resp = await client.get(
                f"/api/v1/workflows/sessions/{session_id}/state",
                headers=headers,
            )
            assert state_resp.status_code == 200
            state_json = state_resp.json()
            assert "/workspace/licensing_matrix.md" in state_json["vfs_files"]

            cancel_resp = await client.post(
                f"/api/v1/workflows/sessions/{session_id}/cancel",
                headers=headers,
            )
            assert cancel_resp.status_code == 200
            assert cancel_resp.json()["status"] == "CANCELLED"
