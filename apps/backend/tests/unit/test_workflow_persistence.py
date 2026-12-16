"""Offline contract tests: SQLAlchemy/transaction boundaries are mocked, not PostgreSQL."""

from __future__ import annotations

import asyncio
import copy
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.dialects import postgresql

from app.core.config import Settings
from app.core.exceptions import AuthorizationError, ConflictError, ValidationError
from app.models.workflow_job import WorkflowJobModel
from app.observability.langfuse_client import LangfuseObservabilityService
from app.repositories.workflow_repo import (
    TERMINAL,
    WorkflowRepository,
    parse_cursor,
    safe_event,
    validate_transition,
)
from app.schemas.common import JobStatus, StreamEventSchema
from app.services.execution_service import ExecutionService
from app.workflows.engine import AgentExecutionEngine
from app.workflows.events import WorkflowEventBus

TENANT = str(uuid.UUID(int=1))
OTHER = str(uuid.UUID(int=2))
NOW = datetime.now(UTC)


def row(status: str = "running") -> WorkflowJobModel:
    return WorkflowJobModel(
        id=uuid.UUID(int=3),
        tenant_id=uuid.UUID(TENANT),
        public_job_id="job_test",
        session_id="session_test",
        workflow_type="foundation_diagnostic",
        status=status,
        owner_token="owner",
        lease_expires_at=NOW + timedelta(seconds=60),
        event_sequence=0,
        cancel_requested=False,
        created_at=NOW,
        updated_at=NOW,
        thread_id=f"{TENANT}:session_test",
        workspace_id=uuid.UUID(int=4),
    )


def event(status: JobStatus = JobStatus.RUNNING) -> StreamEventSchema:
    return StreamEventSchema(
        event_id="old",
        event_type="agent_progress",
        job_id="job_test",
        status=status,
        message="SYNTHETIC_RAW_PROMPT_25",
        data={},
    )


def result(value):
    response = MagicMock()
    response.scalar_one_or_none.return_value = value
    response.scalar_one.return_value = value
    response.scalars.return_value = value
    return response


def database(*values):
    """A mocked SQLAlchemy transaction with in-test rollback restoration only."""
    session = MagicMock()
    session.execute = AsyncMock(side_effect=[result(v) for v in values])
    session.flush = AsyncMock()
    db = MagicMock()
    db.commits = 0
    db.rollbacks = 0

    @asynccontextmanager
    async def tenant_session(tenant):
        assert tenant == uuid.UUID(TENANT)
        snapshots = [
            (v, copy.deepcopy(v.__dict__)) for v in values if isinstance(v, WorkflowJobModel)
        ]
        try:
            yield session
            db.commits += 1
        except BaseException:
            db.rollbacks += 1
            for record, snapshot in snapshots:
                record.__dict__.update(snapshot)
            raise

    db.tenant_session = tenant_session
    return db, session


@pytest.mark.parametrize(
    "current,target",
    [
        ("queued", "running"),
        ("queued", "cancelled"),
        ("running", "running"),
        ("running", "awaiting_hitl"),
        ("running", "completed"),
        ("running", "failed"),
        ("running", "cancelled"),
        ("awaiting_hitl", "running"),
        ("awaiting_hitl", "cancelled"),
    ],
)
def test_valid_transitions(current, target):
    validate_transition(current, JobStatus(target))


@pytest.mark.parametrize("status", list(TERMINAL))
def test_terminal_states_cannot_be_overwritten(status):
    for target in JobStatus:
        with pytest.raises(ConflictError):
            validate_transition(status, target)


@pytest.mark.parametrize(
    "cursor",
    ["", "job_other:1", "job_test:0", "job_test:-1", "job_test:1\n", "job_test:99999999999"],
)
def test_invalid_cross_job_cursors(cursor):
    with pytest.raises(ValidationError):
        parse_cursor("job_test", cursor)


def test_cursor_and_event_privacy():
    assert parse_cursor("job_test", None) == 0
    assert parse_cursor("job_test", "job_test:12") == 12
    original = event()
    original.data = {
        "prompt": "SYNTHETIC_RAW_PROMPT_25",
        "authorization": "SYNTHETIC_AUTH_25",
        "metadata": {"gate_id": "gate_1", "raw_document": "SYNTHETIC_DOCUMENT_25"},
    }
    safe = safe_event(original, 1)
    assert safe.event_id == "job_test:1" and safe.data["metadata"] == {"gate_id": "gate_1"}
    assert "SYNTHETIC" not in safe.model_dump_json()
    assert original.message == "SYNTHETIC_RAW_PROMPT_25"


async def test_append_locks_tenant_job_and_commits_status_with_event():
    record = row()
    db, session = database(record, NOW)
    repository = WorkflowRepository(db)
    safe = await repository.append(
        TENANT, event(JobStatus.AWAITING_HITL), "owner", checkpoint_id="checkpoint1"
    )
    assert db.commits == 1 and record.event_sequence == 1
    session.flush.assert_awaited_once()
    assert record.status == "awaiting_hitl" and record.owner_token is None
    assert record.checkpoint_id == "checkpoint1"
    stored = session.add.call_args.args[0]
    assert stored.tenant_id == record.tenant_id and stored.job_id == record.id
    assert stored.event_json == safe.model_dump(mode="json")
    sql = str(session.execute.call_args_list[0].args[0].compile(dialect=postgresql.dialect()))
    assert "FOR UPDATE" in sql and "tenant_id =" in sql and "public_job_id =" in sql


@pytest.mark.parametrize("change", ["expired", "wrong_owner", "terminal", "cancelled"])
async def test_append_rejects_unsafe_writer(change):
    record = row()
    if change == "expired":
        record.lease_expires_at = NOW - timedelta(seconds=1)
    if change == "wrong_owner":
        record.owner_token = "different"
    if change == "terminal":
        record.status = "completed"
    if change == "cancelled":
        record.cancel_requested = True
    db, session = database(record, NOW)
    with pytest.raises(ConflictError):
        await WorkflowRepository(db).append(TENANT, event(), "owner")
    assert db.rollbacks == 1 and db.commits == 0 and record.event_sequence == 0
    session.add.assert_not_called()


async def test_duplicate_claim_rejected_without_takeover():
    record = row("queued")
    record.owner_token = None
    db, _ = database(record, NOW, record)
    repo = WorkflowRepository(db)
    await repo.claim(TENANT, "job_test", "owner1")
    with pytest.raises(ConflictError):
        await repo.claim(TENANT, "job_test", "owner2")
    assert record.owner_token == "owner1" and record.status == "running"
    _.flush.assert_awaited_once()


@pytest.mark.parametrize(
    "status", ["queued", "awaiting_hitl", "running", "completed", "failed", "cancelled"]
)
async def test_cancellation_without_local_handle(status):
    record = row(status)
    db, session = database(record)
    await WorkflowRepository(db).cancel(TENANT, "job_test")
    if status in {"queued", "awaiting_hitl"}:
        assert record.status == "cancelled" and record.event_sequence == 1
        assert session.add.call_args.args[0].event_json["status"] == "cancelled"
    elif status == "running":
        assert record.cancel_requested and record.status == "running"
        session.add.assert_not_called()
    else:
        assert record.status == status and not record.cancel_requested
    assert session.flush.await_count == (0 if status in TERMINAL else 1)


async def test_replay_query_order_limit_tenant_and_cursor():
    record = row("completed")
    record.event_sequence = 3
    stored = SimpleNamespace(
        event_json=safe_event(event(JobStatus.COMPLETED), 3).model_dump(mode="json")
    )
    db, session = database(record, [stored])
    events, status = await WorkflowRepository(db).page(TENANT, "job_test", "job_test:2")
    assert status == "completed" and [e.event_id for e in events] == ["job_test:3"]
    stmt = session.execute.call_args_list[1].args[0]
    compiled = stmt.compile(dialect=postgresql.dialect())
    assert "ORDER BY" in str(compiled) and "LIMIT" in str(compiled)
    assert 2 in compiled.params.values() and uuid.UUID(TENANT) in compiled.params.values()


async def test_future_cursor_and_page_bound_rejected():
    db, session = database(row())
    repo = WorkflowRepository(db)
    with pytest.raises(ValidationError):
        await repo.page(TENANT, "job_test", "job_test:3")
    with pytest.raises(ValidationError):
        await repo.page(TENANT, "job_test", None, limit=101)
    assert session.execute.await_count == 1


async def test_replay_to_polling_transition_and_restart_bus():
    repo = MagicMock(spec=WorkflowRepository)
    first = safe_event(event(), 1)
    final = safe_event(event(JobStatus.COMPLETED), 2)
    repo.page = AsyncMock(
        side_effect=[([first], "running"), ([final], "completed"), ([], "completed")]
    )
    bus = WorkflowEventBus(repo)
    collected = [e async for e in bus.subscribe("job_test", tenant_id=TENANT)]
    assert [e.event_id for e in collected] == ["job_test:1", "job_test:2"]
    assert repo.page.await_args_list[1].args[2] == "job_test:1"
    # Fresh bus/process-local registry is irrelevant to durable replay.
    repo.page = AsyncMock(side_effect=[([final], "completed"), ([], "completed")])
    fresh = WorkflowEventBus(repo)
    assert [
        e.event_id
        async for e in fresh.subscribe("job_test", tenant_id=TENANT, after_event_id="job_test:1")
    ] == ["job_test:2"]


async def test_publish_persistence_failure_never_notifies_local_subscribers():
    repo = MagicMock(spec=WorkflowRepository)
    repo.append = AsyncMock(side_effect=RuntimeError("SYNTHETIC_DB_FAILURE_25"))
    bus = WorkflowEventBus(repo)
    with pytest.raises(RuntimeError):
        with bus.publisher(TENANT, "owner"):
            await bus.publish(event())
    assert not bus._history and not bus._subscribers
    with pytest.raises(RuntimeError):
        await bus.publish(event())


async def test_create_persistence_failure_does_not_schedule(monkeypatch):
    import app.workflows.engine as module

    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", MagicMock())
    repo = MagicMock(spec=WorkflowRepository)
    repo.create = AsyncMock(side_effect=RuntimeError("SYNTHETIC_DB_FAILURE_25"))
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )
    with pytest.raises(RuntimeError):
        await engine.submit_job(
            tenant_id=TENANT,
            session_id="session_test",
            workflow_type="foundation_diagnostic",
            input_payload={"user_id": OTHER, "workspace_id": str(uuid.UUID(int=4))},
            user_role="founder",
        )
    assert engine._jobs == {} and engine._tasks == {}


async def test_persisted_status_visible_to_fresh_engine(monkeypatch):
    import app.workflows.engine as module

    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", MagicMock())
    repo = MagicMock(spec=WorkflowRepository)
    repo.get = AsyncMock(return_value=row("awaiting_hitl"))
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    for _ in range(2):
        engine = AgentExecutionEngine(
            settings=cfg,
            event_bus=WorkflowEventBus(repo),
            observability=LangfuseObservabilityService(cfg),
            repository=repo,
            checkpointer=object(),
        )
        status = await engine.fetch_job(tenant_id=TENANT, job_id="job_test")
        assert status.status == JobStatus.AWAITING_HITL and not engine._tasks


async def test_service_rejects_unauthorized_job_before_stream(monkeypatch):
    engine = MagicMock()
    engine.repository.authorize = AsyncMock(side_effect=AuthorizationError("Access denied"))
    engine.fetch_job = AsyncMock()
    service = ExecutionService(engine=engine, event_bus=WorkflowEventBus())
    with pytest.raises(AuthorizationError):
        await service.get_workflow_status(
            tenant_id=TENANT, job_id="job_test", user_id=OTHER, user_role="founder"
        )
    engine.fetch_job.assert_not_awaited()


def test_schema_keeps_legacy_rows_nullable_and_event_scope_composite():
    import app.models  # noqa: F401
    from app.models.workflow_job import WorkflowJobEvent

    assert WorkflowJobModel.__table__.c.public_job_id.nullable
    constraints = WorkflowJobEvent.__table__.foreign_key_constraints
    assert any({e.parent.name for e in c.elements} == {"job_id", "tenant_id"} for c in constraints)
    indexes = WorkflowJobModel.__table__.indexes
    assert any(i.unique and i.name == "uq_workflow_jobs_durable_session" for i in indexes)


@pytest.mark.parametrize("problem", ["gate", "checkpoint", "attestation", "cancelled", "claimed"])
async def test_durable_hitl_preconditions_never_resume_invalid_approval(problem, monkeypatch):
    import app.workflows.engine as module
    from app.agents.contracts import HITLDecisionPayload

    orchestrator = MagicMock()
    orchestrator.recovery_reference = AsyncMock(
        return_value={
            "checkpoint_id": "cp1",
            "gate": {"gate_id": "gate1", "gate_type": "jurisdiction_lock"},
        }
    )
    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", lambda **kwargs: orchestrator)
    repo = MagicMock(spec=WorkflowRepository)
    record = row("awaiting_hitl")
    record.owner_token = None
    record.checkpoint_id = "cp1"
    repo.for_session = AsyncMock(return_value=record)
    repo.claim = AsyncMock(
        side_effect=ConflictError("Already owned") if problem == "claimed" else None
    )
    if problem == "checkpoint":
        record.checkpoint_id = "old"
    if problem == "cancelled":
        record.status = "cancelled"
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )
    decision = HITLDecisionPayload(
        gate_id="wrong" if problem == "gate" else "gate1",
        gate_type="jurisdiction_lock",
        decision="approve",
        authorized_by_user=problem != "attestation",
    )
    with pytest.raises(ConflictError):
        await engine.resume_durable(tenant_id=TENANT, session_id="session_test", decision=decision)
    orchestrator.resume_hitl.assert_not_called()
    assert not engine._tasks


async def test_graph_interrupt_generator_is_drained_before_checkpoint_publication(monkeypatch):
    import app.workflows.engine as module
    from app.workflows.engine import WorkflowJobState

    drained = False

    async def stream(**kwargs):
        nonlocal drained
        yield {"event_type": "hitl_interrupt", "metadata": {"gate_id": "gate1"}}
        drained = True

    async def reference(**kwargs):
        assert drained
        return {"checkpoint_id": "cp1", "gate": {"gate_id": "gate1"}}

    orchestrator = MagicMock()
    orchestrator.stream_setup_workflow = stream
    orchestrator.recovery_reference = reference
    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", lambda **kwargs: orchestrator)
    repo = MagicMock(spec=WorkflowRepository)
    repo.append = AsyncMock()
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    bus = WorkflowEventBus(repo)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=bus,
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )
    state = WorkflowJobState(
        job_id="job_test",
        tenant_id=TENANT,
        session_id="session_test",
        workflow_type="dubai_company_setup",
    )
    with bus.publisher(TENANT, "owner"):
        await engine._orchestrator_runner(state, bus)
    assert state.status == JobStatus.AWAITING_HITL
    assert repo.append.await_count == 1 and repo.append.await_args.kwargs["checkpoint_id"] == "cp1"


async def test_explicit_test_only_local_adapters_lose_state_on_restart(monkeypatch):
    import app.workflows.engine as module

    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", MagicMock())
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    obs = LangfuseObservabilityService(cfg)
    bus = WorkflowEventBus()
    engine = AgentExecutionEngine(settings=cfg, event_bus=bus, observability=obs)
    state = await engine.submit_job(
        tenant_id=TENANT,
        session_id="session_test",
        workflow_type="foundation_diagnostic",
        input_payload={},
    )
    collected = [e async for e in bus.subscribe(state.job_id)]
    assert len(collected) == 2 and state.status == JobStatus.COMPLETED
    fresh = AgentExecutionEngine(settings=cfg, event_bus=WorkflowEventBus(), observability=obs)
    assert fresh.get_job(tenant_id=TENANT, job_id=state.job_id) is None
    assert not fresh._event_bus._history
    await engine.shutdown()


def test_local_only_engine_forbidden_outside_explicit_testing(monkeypatch):
    import app.workflows.engine as module

    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", MagicMock())
    cfg = Settings(_env_file=None, ENVIRONMENT="development", LANGFUSE_ENABLED=False)
    with pytest.raises(RuntimeError, match="persistence"):
        AgentExecutionEngine(
            settings=cfg,
            event_bus=WorkflowEventBus(),
            observability=LangfuseObservabilityService(cfg),
        )


async def test_artifact_only_share_cannot_read_full_workflow(monkeypatch):
    import app.repositories.workflow_repo as module

    db, _ = database(row())
    workspace = MagicMock()
    workspace.check_workspace_access = AsyncMock(
        return_value=(MagicMock(), "shared_artifacts_only")
    )
    monkeypatch.setattr(module, "WorkspaceRepository", lambda *args: workspace)
    with pytest.raises(AuthorizationError):
        await WorkflowRepository(db).authorize(TENANT, "job_test", OTHER, "founder")
    assert db.rollbacks == 1


async def test_cross_tenant_lookup_never_returns_job():
    from app.core.exceptions import NotFoundError

    db, session = database(None)
    with pytest.raises(NotFoundError):
        await WorkflowRepository(db).get(TENANT, "job_other")
    params = session.execute.call_args.args[0].compile(dialect=postgresql.dialect()).params
    assert uuid.UUID(TENANT) in params.values() and "job_other" in params.values()


async def test_replay_is_bounded_per_connection():
    repo = MagicMock(spec=WorkflowRepository)
    repo.page = AsyncMock(return_value=([safe_event(event(), i) for i in range(1, 101)], "running"))
    events = [e async for e in WorkflowEventBus(repo).subscribe("job_test", tenant_id=TENANT)]
    assert len(events) == 1000 and repo.page.await_count == 10


@pytest.mark.parametrize("workflow_type", ["foundation_diagnostic", "dubai_company_setup"])
async def test_durable_engine_completes_only_after_persisted_event(monkeypatch, workflow_type):
    import app.workflows.engine as module
    from app.workflows.engine import WorkflowJobState

    orchestrator = MagicMock()
    orchestrator.recovery_reference = AsyncMock(return_value={"checkpoint_id": "cp_final"})
    orchestrator.get_state = AsyncMock(return_value={"phase": "COMPLETED"})
    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", lambda **kwargs: orchestrator)
    repo = MagicMock(spec=WorkflowRepository)
    repo.claim = AsyncMock()
    repo.append = AsyncMock()
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    bus = WorkflowEventBus(repo)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=bus,
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )

    async def run(state, bus):
        await asyncio.sleep(0)

    state = WorkflowJobState(
        job_id="job_test",
        tenant_id=TENANT,
        session_id="session_test",
        workflow_type=workflow_type,
    )
    await engine._execute_durable(state, run)
    assert repo.claim.await_count == 1 and repo.append.await_count == 2
    assert repo.append.await_args.args[1].status == JobStatus.COMPLETED
    assert state.status == JobStatus.COMPLETED
    assert repo.append.await_args.kwargs["checkpoint_id"] == (
        "cp_final" if workflow_type == "dubai_company_setup" else None
    )
    assert orchestrator.get_state.await_count == (
        1 if workflow_type == "dubai_company_setup" else 0
    )
    assert not engine._jobs


def test_incremental_migration_upgrade_downgrade_sql_and_single_head():
    import importlib.util
    import io
    from pathlib import Path

    from alembic.config import Config
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from alembic.script import ScriptDirectory

    config = Config("alembic.ini")
    script = ScriptDirectory.from_config(config)
    assert script.get_heads() == ["7c20d2510001"]
    revision = script.get_revision("7c20d2510001")
    assert revision.down_revision == "ef9424246c0e"
    path = Path("alembic/versions/7c20d2510001_durable_workflow_jobs_and_events.py")
    spec = importlib.util.spec_from_file_location("_test_workflow_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    stream = io.StringIO()
    context = MigrationContext.configure(
        dialect_name="postgresql", opts={"as_sql": True, "output_buffer": stream}
    )
    with Operations.context(context):
        module.upgrade()
    sql = stream.getvalue()
    assert "FORCE ROW LEVEL SECURITY" in sql and "WITH CHECK" in sql
    assert "FOREIGN KEY(job_id, tenant_id)" in sql
    assert "WHERE public_job_id IS NOT NULL" in sql
    assert "DROP TABLE" not in sql and "DELETE FROM" not in sql
    stream.seek(0)
    stream.truncate(0)
    with Operations.context(context):
        module.downgrade()
    down = stream.getvalue()
    assert "DROP TABLE workflow_job_events" in down
    assert "DROP CONSTRAINT ck_workflow_jobs_event_sequence_nonnegative" in down
    assert "DROP TABLE workflow_jobs" not in down


async def test_human_resume_reaches_next_gate_without_auto_approval(monkeypatch):
    import app.workflows.engine as module
    from app.agents.contracts import HITLDecisionPayload

    record = row("awaiting_hitl")
    record.owner_token = None
    record.checkpoint_id = "cp1"
    reference = {
        "checkpoint_id": "cp1",
        "gate": {"gate_id": "gate1", "gate_type": "jurisdiction_lock"},
    }
    orchestrator = MagicMock()
    orchestrator.recovery_reference = AsyncMock(side_effect=lambda **kwargs: dict(reference))

    async def resume(**kwargs):
        assert kwargs["decision"].authorized_by_user
        yield {
            "event_type": "hitl_interrupt",
            "metadata": {"gate_id": "gate2", "gate_type": "submission_signoff"},
        }
        reference.update(
            checkpoint_id="cp2", gate={"gate_id": "gate2", "gate_type": "submission_signoff"}
        )

    orchestrator.resume_hitl = resume
    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", lambda **kwargs: orchestrator)
    repo = MagicMock(spec=WorkflowRepository)
    repo.for_session = AsyncMock(return_value=record)

    async def claim(tenant, job, owner, **kwargs):
        assert record.status == "awaiting_hitl" and record.owner_token is None
        record.status = "running"
        record.owner_token = owner

    repo.claim = AsyncMock(side_effect=claim)

    async def append(tenant, event, owner, **kwargs):
        assert owner == record.owner_token
        WorkflowRepository._append_locked(MagicMock(), record, event)
        if kwargs.get("checkpoint_id"):
            record.checkpoint_id = kwargs["checkpoint_id"]

    repo.append = AsyncMock(side_effect=append)
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )
    decision = HITLDecisionPayload(
        gate_id="gate1", gate_type="jurisdiction_lock", decision="approve", authorized_by_user=True
    )
    events = await engine.resume_durable(
        tenant_id=TENANT, session_id="session_test", decision=decision
    )
    assert events[-1]["metadata"]["gate_id"] == "gate2"
    assert (
        record.status == "awaiting_hitl"
        and record.checkpoint_id == "cp2"
        and record.owner_token is None
    )
    assert repo.claim.await_count == 1
    with pytest.raises(ConflictError):
        await engine.resume_durable(tenant_id=TENANT, session_id="session_test", decision=decision)
    assert repo.claim.await_count == 1


async def test_event_transaction_failure_rolls_back_mocked_metadata():
    record = row()
    db, session = database(record, NOW)
    session.add.side_effect = RuntimeError("SYNTHETIC_INSERT_FAILURE_25")
    with pytest.raises(RuntimeError):
        await WorkflowRepository(db).append(TENANT, event(JobStatus.COMPLETED), "owner")
    assert record.status == "running" and record.event_sequence == 0 and db.rollbacks == 1


@pytest.mark.parametrize("cancel", [False, True])
async def test_heartbeat_uses_owner_and_persistent_cancel_request(cancel):
    record = row()
    record.cancel_requested = cancel
    db, _ = database(record, NOW)
    assert await WorkflowRepository(db).heartbeat(TENANT, "job_test", "owner") is (not cancel)
    assert record.owner_token == "owner"


async def test_foreground_failure_is_safe_and_propagates(monkeypatch, caplog):
    import app.workflows.engine as module
    from app.core.exceptions import ExternalServiceError
    from app.workflows.engine import WorkflowJobState

    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", MagicMock())
    repo = MagicMock(spec=WorkflowRepository)
    repo.claim = AsyncMock()
    repo.append = AsyncMock()
    repo.get = AsyncMock(return_value=row())
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )

    async def run(state, bus):
        raise ValueError("SYNTHETIC_BUSINESS_ERROR_25")

    state = WorkflowJobState(
        job_id="job_test",
        tenant_id=TENANT,
        session_id="session_test",
        workflow_type="foundation_diagnostic",
    )
    with pytest.raises(ExternalServiceError) as caught:
        await engine._execute_durable(state, run, owner="owner", propagate_errors=True)
    assert "SYNTHETIC_BUSINESS_ERROR_25" not in str(caught.value)
    assert "SYNTHETIC_BUSINESS_ERROR_25" not in caplog.text
    assert repo.append.await_args.args[1].status == JobStatus.FAILED


async def test_invalid_cursor_rejected_before_stream_response():
    from app.api.v1.endpoints.stream import stream_workflow_job_events

    service = MagicMock()
    service.get_workflow_status = AsyncMock()
    service.validate_event_cursor = AsyncMock(side_effect=ValidationError("Invalid cursor"))
    auth = SimpleNamespace(tenant_id=TENANT, user_id=OTHER, role="founder")
    with pytest.raises(ValidationError):
        await stream_workflow_job_events(
            "job_test", last_event_id="job_other:1", auth=auth, service=service
        )
    service.stream_workflow_events.assert_not_called()


async def test_session_response_exposes_current_checkpoint_gate_only_after_authorization():
    engine = MagicMock()
    engine.repository.for_session = AsyncMock(return_value=row("awaiting_hitl"))
    engine.repository.authorize = AsyncMock()
    engine._durable_checkpointer_ready = True
    engine.orchestrator.get_state = AsyncMock(
        return_value={
            "tenant_id": TENANT,
            "session_id": "session_test",
            "phase": "HITL_GATE_1",
            "files": {},
        }
    )
    engine.orchestrator.recovery_reference = AsyncMock(
        return_value={
            "checkpoint_id": "cp1",
            "gate": {"gate_id": "gate1", "gate_type": "jurisdiction_lock"},
        }
    )
    service = ExecutionService(engine=engine, event_bus=WorkflowEventBus())
    response = await service.get_setup_state(
        tenant_id=TENANT, session_id="session_test", user_id=OTHER, user_role="founder"
    )
    assert response["pending_gate"] == {"gate_id": "gate1", "gate_type": "jurisdiction_lock"}
    assert engine.repository.authorize.await_count == 1


async def test_installed_checkpoint_snapshot_preserves_pending_gate_across_orchestrators():
    from langgraph.checkpoint.memory import MemorySaver

    from app.agents.orchestrator import DubaiBizNavigatorOrchestrator
    from evals.dataset import load_dataset
    from evals.run_langfuse_evals import DEFAULT_DATASET_PATH

    cfg = Settings(
        _env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False, MEM0_ENABLED=False
    )
    saver = MemorySaver()
    obs = LangfuseObservabilityService(cfg)
    original = DubaiBizNavigatorOrchestrator(settings=cfg, observability=obs, checkpointer=saver)
    case = load_dataset(DEFAULT_DATASET_PATH)[0]
    events = [
        e
        async for e in original.stream_setup_workflow(
            tenant_id=TENANT,
            session_id="snapshot_test",
            user_id=OTHER,
            startup_intake=case["input"],
        )
    ]
    interrupt = next(e for e in events if e["event_type"] == "hitl_interrupt")
    reference = await original.recovery_reference(tenant_id=TENANT, session_id="snapshot_test")
    assert (
        reference["checkpoint_id"]
        and reference["gate"]["gate_id"] == interrupt["metadata"]["gate_id"]
    )
    fresh = DubaiBizNavigatorOrchestrator(settings=cfg, observability=obs, checkpointer=saver)
    assert await fresh.recovery_reference(tenant_id=TENANT, session_id="snapshot_test") == reference
    assert await fresh.recovery_reference(tenant_id=OTHER, session_id="snapshot_test") == {}


@pytest.mark.parametrize(
    "phase,checkpoint",
    [("CANCELLED", "cp1"), ("FAILED", "cp1"), ("FORM_PREPARATION", "cp1"), ("COMPLETED", None)],
)
async def test_setup_completion_rejects_missing_or_incomplete_checkpoint(
    phase, checkpoint, monkeypatch
):
    import app.workflows.engine as module
    from app.core.exceptions import ExternalServiceError
    from app.workflows.engine import WorkflowJobState

    orchestrator = MagicMock()
    orchestrator.recovery_reference = AsyncMock(return_value={"checkpoint_id": checkpoint})
    orchestrator.get_state = AsyncMock(return_value={"phase": phase})
    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", lambda **kwargs: orchestrator)
    repo = MagicMock(spec=WorkflowRepository)
    repo.get = AsyncMock(return_value=row())
    repo.append = AsyncMock()
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )

    async def run(state, bus):
        pass

    state = WorkflowJobState(
        job_id="job_test",
        tenant_id=TENANT,
        session_id="session_test",
        workflow_type="dubai_company_setup",
    )
    with pytest.raises(ExternalServiceError):
        await engine._execute_durable(state, run, owner="owner", propagate_errors=True)
    assert all(call.args[1].status != JobStatus.COMPLETED for call in repo.append.await_args_list)


@pytest.mark.parametrize(
    "phase,expected", [("CANCELLED", JobStatus.CANCELLED), ("FAILED", JobStatus.FAILED)]
)
async def test_resume_maps_uppercase_graph_terminal_phase(phase, expected, monkeypatch):
    import app.workflows.engine as module
    from app.agents.contracts import HITLDecisionPayload

    record = row("awaiting_hitl")
    record.owner_token = None
    record.checkpoint_id = "cp1"
    orchestrator = MagicMock()
    orchestrator.recovery_reference = AsyncMock(
        return_value={
            "checkpoint_id": "cp1",
            "gate": {"gate_id": "gate1", "gate_type": "jurisdiction_lock"},
        }
    )
    orchestrator.get_state = AsyncMock(return_value={"phase": phase})

    async def resume(**kwargs):
        if False:
            yield {}

    orchestrator.resume_hitl = resume
    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", lambda **kwargs: orchestrator)
    repo = MagicMock(spec=WorkflowRepository)
    repo.for_session = AsyncMock(return_value=record)
    repo.claim = AsyncMock()

    async def append(tenant, event, owner, **kwargs):
        record.status = event.status

    repo.append = AsyncMock(side_effect=append)
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
        checkpointer=object(),
    )
    await engine.resume_durable(
        tenant_id=TENANT,
        session_id="session_test",
        decision=HITLDecisionPayload(
            gate_id="gate1", gate_type="jurisdiction_lock", decision="reject"
        ),
    )
    assert record.status == expected


async def test_durable_cancel_does_not_require_graph_connection_or_local_task():
    engine = MagicMock()
    engine._durable_checkpointer_ready = False
    engine.repository.for_session = AsyncMock(return_value=row("queued"))
    engine.repository.authorize = AsyncMock()
    cancelled = row("cancelled")
    cancelled.cancel_requested = True
    engine.repository.cancel = AsyncMock(return_value=cancelled)
    service = ExecutionService(engine=engine, event_bus=WorkflowEventBus())
    response = await service.cancel_setup_workflow(
        tenant_id=TENANT, session_id="session_test", user_id=OTHER, user_role="founder"
    )
    assert response["status"] == "cancelled" and response["cancel_requested"] is True
    engine.orchestrator.cancel_workflow.assert_not_called()


@pytest.mark.parametrize("workflow_type", ["foundation_diagnostic", "dubai_company_setup"])
async def test_submission_requires_graph_readiness_only_for_setup(workflow_type, monkeypatch):
    import app.workflows.engine as module

    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", MagicMock())
    repo = MagicMock(spec=WorkflowRepository)
    repo.create = AsyncMock()
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        observability=LangfuseObservabilityService(cfg),
        repository=repo,
    )
    engine._execute_durable = AsyncMock()
    kwargs = {
        "tenant_id": TENANT,
        "session_id": "session_test",
        "workflow_type": workflow_type,
        "input_payload": {"user_id": OTHER, "workspace_id": str(uuid.UUID(int=4))},
        "user_role": "founder",
    }
    if workflow_type == "dubai_company_setup":
        with pytest.raises(RuntimeError, match="checkpointer"):
            await engine.submit_job(**kwargs)
        repo.create.assert_not_awaited()
    else:
        await engine.submit_job(**kwargs)
        repo.create.assert_awaited_once()
        await asyncio.gather(*engine._tasks.values())
