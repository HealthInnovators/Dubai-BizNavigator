"""Agent session, execution history, HITL approvals, and checkpoint repositories."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, ConflictError
from app.models.agent_execution import (
    AgentApproval,
    AgentEvent,
    AgentExecution,
    AgentSession,
    AgentTask,
    WorkflowCheckpoint,
)


class AgentExecutionRepository:
    """Tenant-scoped persistence for LangGraph sessions, approvals, and execution logs."""

    def __init__(self, session: AsyncSession, tenant_id: uuid.UUID) -> None:
        self._session = session
        self._tenant_id = tenant_id

    async def create_session(
        self,
        *,
        workspace_id: uuid.UUID,
        user_id: uuid.UUID,
        thread_id: str,
    ) -> AgentSession:
        """Persist an authorized AgentSession mapping `thread_id` to tenant and workspace."""
        record = AgentSession(
            tenant_id=self._tenant_id,
            workspace_id=workspace_id,
            user_id=user_id,
            thread_id=thread_id,
            status="active",
        )
        self._session.add(record)
        await self._session.flush()
        return record

    async def get_session_by_thread(self, *, thread_id: str) -> AgentSession | None:
        """Fetch AgentSession strictly scoped to active tenant."""
        stmt = select(AgentSession).where(
            AgentSession.tenant_id == self._tenant_id,
            AgentSession.thread_id == thread_id,
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    async def assert_thread_authorized(self, *, thread_id: str) -> AgentSession:
        """Verify tenant ownership of `thread_id`; never treat thread_id as secret auth."""
        sess = await self.get_session_by_thread(thread_id=thread_id)
        if sess is None:
            raise AuthorizationError(f"Thread '{thread_id}' is not authorized for current tenant.")
        return sess

    async def create_execution(
        self,
        *,
        session_id: uuid.UUID,
        agent_name: str,
        trace_id: str | None = None,
    ) -> AgentExecution:
        """Create an execution row."""
        row = AgentExecution(
            tenant_id=self._tenant_id,
            session_id=session_id,
            agent_name=agent_name,
            status="running",
            trace_id=trace_id,
            started_at=datetime.now(UTC),
        )
        self._session.add(row)
        await self._session.flush()
        return row

    async def add_task(
        self,
        *,
        execution_id: uuid.UUID,
        agent_name: str,
        task_key: str,
        input_summary: dict[str, Any] | None = None,
    ) -> AgentTask:
        """Persist an agent sub-task record."""
        task = AgentTask(
            tenant_id=self._tenant_id,
            execution_id=execution_id,
            agent_name=agent_name,
            task_key=task_key,
            status="running",
            input_summary=input_summary or {},
        )
        self._session.add(task)
        await self._session.flush()
        return task

    async def record_event(
        self,
        *,
        execution_id: uuid.UUID,
        event_type: str,
        agent_name: str,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> AgentEvent:
        """Persist a workflow stream event."""
        evt = AgentEvent(
            tenant_id=self._tenant_id,
            execution_id=execution_id,
            event_type=event_type,
            agent_name=agent_name,
            message=message,
            payload_json=payload or {},
        )
        self._session.add(evt)
        await self._session.flush()
        return evt

    async def create_approval_gate(
        self,
        *,
        session_id: uuid.UUID,
        workspace_id: uuid.UUID,
        gate_type: str,
        payload_snapshot: dict[str, Any],
    ) -> AgentApproval:
        """Create a pending Human-in-the-Loop approval gate."""
        gate = AgentApproval(
            tenant_id=self._tenant_id,
            session_id=session_id,
            workspace_id=workspace_id,
            gate_type=gate_type,
            status="pending",
            payload_snapshot=payload_snapshot,
        )
        self._session.add(gate)
        await self._session.flush()
        return gate

    async def decide_approval_gate(
        self,
        *,
        approval_id: uuid.UUID,
        user_id: uuid.UUID,
        decision: str,
        notes: str = "",
    ) -> AgentApproval:
        """Approve or reject a pending HITL gate."""
        if decision not in {"approved", "rejected"}:
            raise ConflictError(f"Invalid HITL decision '{decision}'.")

        stmt = select(AgentApproval).where(
            AgentApproval.tenant_id == self._tenant_id,
            AgentApproval.id == approval_id,
        )
        gate = (await self._session.execute(stmt)).scalar_one_or_none()
        if gate is None:
            raise AuthorizationError("Approval gate not found for active tenant.")
        if gate.status != "pending":
            raise ConflictError(f"Approval gate already resolved with status '{gate.status}'.")

        gate.status = decision
        gate.decided_by_user_id = user_id
        gate.decision_notes = notes
        gate.decided_at = datetime.now(UTC)
        await self._session.flush()
        return gate

    async def record_checkpoint_metadata(
        self,
        *,
        session_id: uuid.UUID,
        thread_id: str,
        langgraph_checkpoint_id: str,
        parent_checkpoint_id: str | None = None,
        gate_stage: str = "running",
        state_summary: dict[str, Any] | None = None,
    ) -> WorkflowCheckpoint:
        """Index a persisted LangGraph checkpoint under tenant RLS."""
        cp = WorkflowCheckpoint(
            tenant_id=self._tenant_id,
            session_id=session_id,
            thread_id=thread_id,
            langgraph_checkpoint_id=langgraph_checkpoint_id,
            parent_checkpoint_id=parent_checkpoint_id,
            gate_stage=gate_stage,
            state_summary=state_summary or {},
        )
        self._session.add(cp)
        await self._session.flush()
        return cp

    async def list_checkpoints(self, *, thread_id: str) -> Sequence[WorkflowCheckpoint]:
        """Return checkpoint history for an authorized thread."""
        stmt = (
            select(WorkflowCheckpoint)
            .where(
                WorkflowCheckpoint.tenant_id == self._tenant_id,
                WorkflowCheckpoint.thread_id == thread_id,
            )
            .order_by(WorkflowCheckpoint.created_at.asc())
        )
        return (await self._session.execute(stmt)).scalars().all()
