"""Integration tests for PostgreSQL-backed LangGraph checkpointing, HITL interrupts, restart recovery, and thread auth."""

from __future__ import annotations

import uuid
from typing import TypedDict

import pytest
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from app.core.config import Settings
from app.core.exceptions import AuthorizationError, ConflictError
from app.database.session import DatabaseManager
from app.repositories.agent_repo import AgentExecutionRepository
from app.repositories.identity_repo import IdentityRepository
from app.repositories.workspace_repo import WorkspaceRepository
from app.workflows.checkpointer import (
    AuthorizedCheckpointerService,
    PostgresCheckpointerManager,
)


class _GateState(TypedDict):
    company_name: str
    selected_authority: str
    status: str


def _build_hitl_graph(checkpointer: object) -> object:
    def prepare_options(state: _GateState) -> dict[str, str]:
        return {"status": "options_ready"}

    def jurisdiction_gate(state: _GateState) -> dict[str, str]:
        decision = interrupt({"gate": "jurisdiction_lock", "company": state["company_name"]})
        return {
            "selected_authority": str(decision.get("authority", "")),
            "status": "approved" if decision.get("approved") else "rejected",
        }

    builder: StateGraph[_GateState] = StateGraph(_GateState)
    builder.add_node("prepare_options", prepare_options)
    builder.add_node("jurisdiction_gate", jurisdiction_gate)
    builder.add_edge(START, "prepare_options")
    builder.add_edge("prepare_options", "jurisdiction_gate")
    builder.add_edge("jurisdiction_gate", END)
    return builder.compile(checkpointer=checkpointer)  # type: ignore[arg-type]


async def test_langgraph_postgres_interrupt_restart_recovery_and_auth(
    test_settings: Settings,
) -> None:
    """Verify durable interrupts survive process restart and reject cross-tenant thread access."""
    db = DatabaseManager(test_settings)
    mgr1 = PostgresCheckpointerManager(test_settings)
    mgr2: PostgresCheckpointerManager | None = None

    slug_a = f"lg-a-{uuid.uuid4().hex[:8]}"
    slug_b = f"lg-b-{uuid.uuid4().hex[:8]}"

    try:
        saver1 = await mgr1.startup()

        async with db.system_session() as s:
            org_a, user_a, _ = await IdentityRepository(s).create_organization_with_admin(
                org_name="LG Tenant A",
                org_slug=slug_a,
                admin_email=f"a@{slug_a}.ae",
                admin_password="Password123!",
                admin_full_name="A",
            )
        async with db.system_session() as s:
            org_b, _, _ = await IdentityRepository(s).create_organization_with_admin(
                org_name="LG Tenant B",
                org_slug=slug_b,
                admin_email=f"b@{slug_b}.ae",
                admin_password="Password123!",
                admin_full_name="B",
            )

        # Create workspace, session, and HITL gate row under Tenant A RLS
        async with db.tenant_session(org_a.id) as sess_a:
            ws_a = await WorkspaceRepository(sess_a, org_a.id).create_workspace(
                owner_user_id=user_a.id, name="Falcon AI Formation"
            )
            agent_repo = AgentExecutionRepository(sess_a, org_a.id)
            thread_id = AuthorizedCheckpointerService.build_thread_id(org_a.id, uuid.uuid4())
            agent_sess = await agent_repo.create_session(
                workspace_id=ws_a.id,
                user_id=user_a.id,
                thread_id=thread_id,
            )
            gate = await agent_repo.create_approval_gate(
                session_id=agent_sess.id,
                workspace_id=ws_a.id,
                gate_type="jurisdiction_lock",
                payload_snapshot={"options": ["DET", "DMCC"]},
            )
            gate_id = gate.id

        # Run LangGraph workflow until Gate 1 HITL interrupt
        graph1: object = _build_hitl_graph(saver1)
        config = {"configurable": {"thread_id": thread_id}}
        interrupted_result = await graph1.ainvoke(  # type: ignore[attr-defined]
            {"company_name": "Falcon AI", "selected_authority": "", "status": "init"},
            config=config,
        )
        assert "__interrupt__" in interrupted_result

        # Simulate process restart: close checkpointer pool & instantiate brand new manager
        await mgr1.shutdown()

        mgr2 = PostgresCheckpointerManager(test_settings)
        saver2 = await mgr2.startup()
        auth_cp = AuthorizedCheckpointerService(db=db, checkpointer_manager=mgr2)

        # Security guarantee: Even knowing exact thread_id, Tenant B is DENIED access!
        with pytest.raises(AuthorizationError):
            await auth_cp.get_latest_state(tenant_id=org_b.id, thread_id=thread_id)

        # Tenant A can inspect interrupted checkpoint state after restart
        latest = await auth_cp.get_latest_state(tenant_id=org_a.id, thread_id=thread_id)
        assert latest is not None
        assert latest["channel_values"]["company_name"] == "Falcon AI"
        assert latest["channel_values"]["status"] == "options_ready"

        # Tenant A approves HITL gate in PostgreSQL (and duplicate approval raises ConflictError)
        async with db.tenant_session(org_a.id) as sess_a:
            agent_repo = AgentExecutionRepository(sess_a, org_a.id)
            approved_gate = await agent_repo.decide_approval_gate(
                approval_id=gate_id,
                user_id=user_a.id,
                decision="approved",
                notes="Proceed with DMCC",
            )
            assert approved_gate.status == "approved"
            await agent_repo.record_checkpoint_metadata(
                session_id=agent_sess.id,
                thread_id=thread_id,
                langgraph_checkpoint_id=str(latest["checkpoint_id"]),
                gate_stage="gate_1_approved",
            )
            history = await agent_repo.list_checkpoints(thread_id=thread_id)
            assert len(history) == 1

            with pytest.raises(ConflictError):
                await agent_repo.decide_approval_gate(
                    approval_id=gate_id,
                    user_id=user_a.id,
                    decision="rejected",
                )

        # Resume graph after restart using fresh saver2 pool
        graph2: object = _build_hitl_graph(saver2)
        resumed = await graph2.ainvoke(  # type: ignore[attr-defined]
            Command(resume={"approved": True, "authority": "DMCC"}),
            config=config,
        )
        assert resumed["status"] == "approved"
        assert resumed["selected_authority"] == "DMCC"
    finally:
        await mgr1.shutdown()
        if mgr2 is not None:
            await mgr2.shutdown()
        await db.dispose()
