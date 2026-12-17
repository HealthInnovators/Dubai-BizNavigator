"""PostgreSQL job metadata and ordered event journal; no graph-state duplication."""

from __future__ import annotations

import re
import uuid
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AuthorizationError, ConflictError, NotFoundError, ValidationError
from app.core.rbac import PermissionCode, has_permission
from app.database.session import DatabaseManager
from app.models.agent_execution import AgentSession
from app.models.identity import Organization, OrganizationMember, Role, User
from app.models.workflow_job import WorkflowJobEvent, WorkflowJobModel
from app.observability.redaction import build_allowlisted_metadata
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.common import JobStatus, StreamEventSchema

TERMINAL = frozenset({JobStatus.COMPLETED, JobStatus.FAILED, JobStatus.CANCELLED})
TRANSITIONS = {
    JobStatus.QUEUED: {JobStatus.RUNNING, JobStatus.CANCELLED},
    JobStatus.RUNNING: {JobStatus.RUNNING, JobStatus.AWAITING_HITL, *TERMINAL},
    JobStatus.AWAITING_HITL: {JobStatus.RUNNING, JobStatus.CANCELLED},
}
SAFE_MESSAGES = {
    JobStatus.QUEUED: "Workflow queued.",
    JobStatus.RUNNING: "Workflow execution in progress.",
    JobStatus.AWAITING_HITL: "Human authorization required before continuing.",
    JobStatus.COMPLETED: "Workflow execution completed.",
    JobStatus.FAILED: "Workflow execution interrupted or failed; recovery review required.",
    JobStatus.CANCELLED: "Workflow execution cancelled.",
}


def validate_transition(current: str, target: JobStatus) -> None:
    if target not in TRANSITIONS.get(JobStatus(current), set()):
        raise ConflictError("Invalid workflow lifecycle transition.")


def parse_cursor(job_id: str, cursor: str | None) -> int:
    if cursor is None:
        return 0
    match = re.fullmatch(re.escape(job_id) + r":([1-9][0-9]{0,9})", cursor)
    if match is None:
        raise ValidationError("Invalid event cursor for this job.")
    return int(match[1])


def safe_event(event: StreamEventSchema, sequence: int) -> StreamEventSchema:
    """Persist fixed messages and allowlisted metadata, never raw graph/tool output."""
    allowed_types = {
        "execution_status",
        "agent_progress",
        "agent_started",
        "agent_completed",
        "hitl_interrupt",
        "stream_complete",
        "stream_error",
        "agent_error",
    }
    data: dict[str, Any] = dict(build_allowlisted_metadata(event.data))
    metadata = event.data.get("metadata")
    if isinstance(metadata, dict):
        data["metadata"] = build_allowlisted_metadata(metadata)
    return event.model_copy(
        update={
            "event_id": f"{event.job_id}:{sequence}",
            "event_type": event.event_type
            if event.event_type in allowed_types
            else "agent_progress",
            "message": SAFE_MESSAGES[event.status],
            "data": data,
        }
    )


class WorkflowRepository:
    """Each operation commits its own tenant-bound transaction, failing closed."""

    def __init__(self, database: DatabaseManager) -> None:
        self.database = database

    async def _row(
        self, session: AsyncSession, tenant: uuid.UUID, job_id: str, *, lock: bool = False
    ) -> WorkflowJobModel:
        stmt = select(WorkflowJobModel).where(
            WorkflowJobModel.tenant_id == tenant, WorkflowJobModel.public_job_id == job_id
        )
        if lock:
            stmt = stmt.with_for_update()
        row = (await session.execute(stmt)).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Workflow job not found for tenant.")
        return row

    async def create(
        self,
        *,
        tenant_id: str,
        session_id: str,
        job_id: str,
        workflow_type: str,
        trace_id: str,
        user_id: str,
        role: str,
        workspace_id: str,
    ) -> WorkflowJobModel:
        try:
            tenant, user, workspace = (
                uuid.UUID(tenant_id),
                uuid.UUID(user_id),
                uuid.UUID(workspace_id),
            )
        except ValueError:
            raise ValidationError(
                "Valid tenant, user and workspace identifiers are required."
            ) from None
        try:
            async with self.database.tenant_session(tenant) as session:
                await WorkspaceRepository(session, tenant).check_workspace_access(
                    workspace_id=workspace, user_id=user, role_name=role, required_level="edit"
                )
                thread = f"{tenant_id}:{session_id}"
                existing = (
                    await session.execute(
                        select(AgentSession)
                        .where(AgentSession.tenant_id == tenant, AgentSession.thread_id == thread)
                        .with_for_update()
                    )
                ).scalar_one_or_none()
                if existing is None:
                    existing = AgentSession(
                        id=uuid.uuid4(),
                        tenant_id=tenant,
                        workspace_id=workspace,
                        user_id=user,
                        thread_id=thread,
                        status="active",
                    )
                    session.add(existing)
                    await session.flush()
                elif existing.workspace_id != workspace:
                    raise AuthorizationError("Workflow session belongs to another workspace.")
                row = WorkflowJobModel(
                    id=uuid.uuid4(),
                    tenant_id=tenant,
                    public_job_id=job_id,
                    session_id=session_id,
                    workflow_type=workflow_type,
                    status="queued",
                    trace_id=trace_id,
                    payload={},
                    workspace_id=workspace,
                    agent_session_id=existing.id,
                    thread_id=thread,
                    cancel_requested=False,
                    event_sequence=0,
                )
                session.add(row)
                await session.flush()
            return row
        except IntegrityError:
            raise ConflictError("A workflow job already exists for this session.") from None

    async def get(self, tenant_id: str, job_id: str) -> WorkflowJobModel:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            return await self._row(session, tenant, job_id)

    async def list_jobs(self, tenant_id: str) -> list[WorkflowJobModel]:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            return list(
                (
                    await session.execute(
                        select(WorkflowJobModel)
                        .where(
                            WorkflowJobModel.tenant_id == tenant,
                            WorkflowJobModel.public_job_id.is_not(None),
                        )
                        .order_by(WorkflowJobModel.created_at.desc())
                        .limit(100)
                    )
                ).scalars()
            )

    async def for_session(self, tenant_id: str, session_id: str) -> WorkflowJobModel:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            row = (
                await session.execute(
                    select(WorkflowJobModel).where(
                        WorkflowJobModel.tenant_id == tenant,
                        WorkflowJobModel.session_id == session_id,
                        WorkflowJobModel.public_job_id.is_not(None),
                    )
                )
            ).scalar_one_or_none()
            if row is None:
                raise NotFoundError("Workflow session not found for tenant.")
            return row

    async def authorize(
        self, tenant_id: str, job_id: str, user_id: str, role: str, *, write: bool = False
    ) -> WorkflowJobModel:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            row = await self._row(session, tenant, job_id)
            if row.workspace_id is None:
                raise AuthorizationError("Legacy job requires operator authorization review.")
            _, access = await WorkspaceRepository(session, tenant).check_workspace_access(
                workspace_id=row.workspace_id,
                user_id=uuid.UUID(user_id),
                role_name=role,
                required_level="edit" if write else "view",
            )
            if access == "shared_artifacts_only":
                raise AuthorizationError("Artifact-only access does not authorize workflow state.")
            return row

    async def claim(
        self,
        tenant_id: str,
        job_id: str,
        owner: str,
        *,
        resume: bool = False,
        expected_checkpoint_id: str | None = None,
    ) -> None:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            row = await self._row(session, tenant, job_id, lock=True)
            self._validate_claim(row, resume=resume)
            if resume and (
                not expected_checkpoint_id or row.checkpoint_id != expected_checkpoint_id
            ):
                raise ConflictError("Checkpoint changed before approval ownership was acquired.")
            now = (await session.execute(select(func.now()))).scalar_one()
            self._claim_locked(row, owner, now, resume=resume)
            await session.flush()

    @staticmethod
    def _validate_claim(row: WorkflowJobModel, *, resume: bool = False) -> None:
        expected = JobStatus.AWAITING_HITL if resume else JobStatus.QUEUED
        if row.status != expected or row.owner_token or row.cancel_requested or row.error_message:
            raise ConflictError("Workflow cannot be claimed in its current state.")

    @staticmethod
    def _claim_locked(row: WorkflowJobModel, owner: str, now: Any, *, resume: bool = False) -> None:
        WorkflowRepository._validate_claim(row, resume=resume)
        row.status = JobStatus.RUNNING
        row.owner_token = owner
        row.lease_expires_at = now + timedelta(seconds=60)

    async def claim_next_diagnostic(self, tenant_id: str, owner: str) -> WorkflowJobModel | None:
        """Claim first execution only; no tenant discovery, setup reconstruction or takeover."""
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            candidates = (
                await session.execute(
                    select(WorkflowJobModel)
                    .where(
                        WorkflowJobModel.tenant_id == tenant,
                        WorkflowJobModel.public_job_id.is_not(None),
                        WorkflowJobModel.workflow_type == "foundation_diagnostic",
                        WorkflowJobModel.status == JobStatus.QUEUED,
                        WorkflowJobModel.owner_token.is_(None),
                        WorkflowJobModel.cancel_requested.is_(False),
                        WorkflowJobModel.error_message.is_(None),
                    )
                    .order_by(WorkflowJobModel.created_at, WorkflowJobModel.id)
                    .limit(10)
                    .with_for_update(skip_locked=True, of=WorkflowJobModel)
                )
            ).scalars()
            for row in candidates:
                if not await self._diagnostic_references_authorized(session, tenant, row):
                    # Fixed classification, not a terminal state or raw exception payload.
                    row.error_message = "dispatch_reference_review_required"
                    continue
                now = (await session.execute(select(func.now()))).scalar_one()
                self._claim_locked(row, owner, now)
                await session.flush()
                return row
            await session.flush()
            return None

    async def _diagnostic_references_authorized(
        self, session: AsyncSession, tenant: uuid.UUID, row: WorkflowJobModel
    ) -> bool:
        if (
            not row.workspace_id
            or not row.agent_session_id
            or row.tenant_id != tenant
            or row.thread_id != f"{tenant}:{row.session_id}"
            or row.event_sequence != 0
            or row.checkpoint_id
            or row.lease_expires_at is not None
        ):
            return False
        agent = (
            await session.execute(
                select(AgentSession).where(
                    AgentSession.tenant_id == tenant,
                    AgentSession.id == row.agent_session_id,
                    AgentSession.workspace_id == row.workspace_id,
                    AgentSession.thread_id == row.thread_id,
                    AgentSession.status == "active",
                )
            )
        ).scalar_one_or_none()
        if agent is None:
            return False
        role = (
            await session.execute(
                select(Role.name)
                .join(OrganizationMember, OrganizationMember.role_id == Role.id)
                .join(User, User.id == OrganizationMember.user_id)
                .join(Organization, Organization.id == OrganizationMember.organization_id)
                .where(
                    OrganizationMember.tenant_id == tenant,
                    OrganizationMember.organization_id == tenant,
                    OrganizationMember.user_id == agent.user_id,
                    User.tenant_id == tenant,
                    User.is_active.is_(True),
                    Organization.status == "active",
                )
            )
        ).scalar_one_or_none()
        if role is None or not has_permission(role, PermissionCode.WORKFLOW_EXECUTE):
            return False
        try:
            await WorkspaceRepository(session, tenant).check_workspace_access(
                workspace_id=row.workspace_id,
                user_id=agent.user_id,
                role_name=role,
                required_level="edit",
            )
        except (AuthorizationError, NotFoundError):
            return False
        return True

    async def recovery_snapshot(self, tenant_id: str, job_id: str) -> tuple[WorkflowJobModel, Any]:
        """Read-only information, not a claim; use the database clock for lease assessment."""
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            row = await self._row(session, tenant, job_id)
            now = (await session.execute(select(func.now()))).scalar_one()
            return row, now

    async def heartbeat(self, tenant_id: str, job_id: str, owner: str) -> bool:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            row = await self._row(session, tenant, job_id, lock=True)
            now = (await session.execute(select(func.now()))).scalar_one()
            self._check_owner(row, owner, now)
            if row.cancel_requested:
                return False
            row.lease_expires_at = now + timedelta(seconds=60)
            await session.flush()
            return True

    @staticmethod
    def _check_owner(row: WorkflowJobModel, owner: str, now: Any) -> None:
        if row.owner_token != owner or row.lease_expires_at is None or row.lease_expires_at <= now:
            raise ConflictError(
                "Workflow ownership is missing or expired; operator review required."
            )

    async def append(
        self,
        tenant_id: str,
        event: StreamEventSchema,
        owner: str | None,
        *,
        checkpoint_id: str | None = None,
    ) -> StreamEventSchema:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            row = await self._row(session, tenant, event.job_id, lock=True)
            now = (await session.execute(select(func.now()))).scalar_one()
            self._check_owner(row, owner or "", now)
            if row.cancel_requested and event.status != JobStatus.CANCELLED:
                raise ConflictError("Workflow cancellation was requested.")
            validate_transition(row.status, event.status)
            result = self._append_locked(session, row, event)
            if checkpoint_id is not None:
                row.checkpoint_id = checkpoint_id
            # tenant_session clears its RLS binding before commit; flush while bound.
            await session.flush()
        return result

    @staticmethod
    def _append_locked(
        session: Any, row: WorkflowJobModel, event: StreamEventSchema
    ) -> StreamEventSchema:
        row.event_sequence += 1
        result = safe_event(event, row.event_sequence)
        row.status = event.status
        if event.status != JobStatus.RUNNING:
            row.owner_token = None
            row.lease_expires_at = None
        session.add(
            WorkflowJobEvent(
                tenant_id=row.tenant_id,
                job_id=row.id,
                sequence=row.event_sequence,
                event_json=result.model_dump(mode="json"),
            )
        )
        return result

    async def cancel(self, tenant_id: str, job_id: str) -> WorkflowJobModel:
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            row = await self._row(session, tenant, job_id, lock=True)
            if row.status in TERMINAL:
                return row
            row.cancel_requested = True
            if row.status in {JobStatus.QUEUED, JobStatus.AWAITING_HITL}:
                self._append_locked(
                    session,
                    row,
                    StreamEventSchema(
                        event_id="pending",
                        event_type="stream_complete",
                        job_id=job_id,
                        status=JobStatus.CANCELLED,
                        message="",
                        data={},
                    ),
                )
            await session.flush()
        return row

    async def page(
        self, tenant_id: str, job_id: str, cursor: str | None, *, limit: int = 100
    ) -> tuple[list[StreamEventSchema], str]:
        if not 1 <= limit <= 100:
            raise ValidationError("Replay page size must be between 1 and 100.")
        sequence = parse_cursor(job_id, cursor)
        tenant = uuid.UUID(tenant_id)
        async with self.database.tenant_session(tenant) as session:
            # Read status first: a terminal state and its final event commit together.
            row = await self._row(session, tenant, job_id)
            if sequence > row.event_sequence:
                raise ValidationError("Event cursor is beyond this stream.")
            events = (
                await session.execute(
                    select(WorkflowJobEvent)
                    .where(
                        WorkflowJobEvent.tenant_id == tenant,
                        WorkflowJobEvent.job_id == row.id,
                        WorkflowJobEvent.sequence > sequence,
                    )
                    .order_by(WorkflowJobEvent.sequence)
                    .limit(limit)
                )
            ).scalars()
            return [StreamEventSchema.model_validate(e.event_json) for e in events], row.status
