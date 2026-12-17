"""Offline dispatch/recovery contracts; SQLAlchemy and worker boundaries are mocked."""

from __future__ import annotations

import asyncio
import uuid
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.dialects import postgresql

from app.core.config import Environment, Settings
from app.core.exceptions import ConflictError
from app.models.agent_execution import AgentSession
from app.models.workflow_job import WorkflowJobModel
from app.repositories.workflow_repo import WorkflowRepository
from app.workflows.recovery import assess_recovery

TENANT = uuid.UUID(int=11)
NOW = datetime.now(UTC)


def row(**updates):
    values = {
        "id": uuid.UUID(int=12),
        "tenant_id": TENANT,
        "public_job_id": "job_dispatch",
        "session_id": "session_d",
        "thread_id": f"{TENANT}:session_d",
        "workflow_type": "foundation_diagnostic",
        "workspace_id": uuid.UUID(int=13),
        "agent_session_id": uuid.UUID(int=14),
        "status": "queued",
        "owner_token": None,
        "lease_expires_at": None,
        "cancel_requested": False,
        "event_sequence": 0,
        "checkpoint_id": None,
        "error_message": None,
        "created_at": NOW,
        "updated_at": NOW,
        "trace_id": None,
    }
    values.update(updates)
    return WorkflowJobModel(**values)


def db_for(*values, fail_commit=False):
    session = MagicMock()
    results = []
    for value in values:
        result = MagicMock()
        result.scalar_one_or_none.return_value = value
        result.scalar_one.return_value = value
        result.scalars.return_value = value
        results.append(result)
    session.execute = AsyncMock(side_effect=results)
    session.flush = AsyncMock()
    db = MagicMock()

    @asynccontextmanager
    async def scoped(tenant):
        assert tenant == TENANT
        yield session
        if fail_commit:
            raise RuntimeError("SYNTHETIC_COMMIT_FAILURE")

    db.tenant_session = scoped
    return db, session


def agent():
    return AgentSession(
        id=uuid.UUID(int=14),
        tenant_id=TENANT,
        workspace_id=uuid.UUID(int=13),
        user_id=uuid.UUID(int=15),
        thread_id=f"{TENANT}:session_d",
        status="active",
    )


async def test_dispatch_claim_scopes_and_locks_then_commits(monkeypatch):
    import app.repositories.workflow_repo as module

    record = row()
    db, session = db_for([record], agent(), "founder", NOW)
    workspace = MagicMock()
    workspace.check_workspace_access = AsyncMock(return_value=(MagicMock(), "owner"))
    monkeypatch.setattr(module, "WorkspaceRepository", lambda *args: workspace)
    claimed = await WorkflowRepository(db).claim_next_diagnostic(str(TENANT), "owner")
    assert claimed is record and record.status == "running" and record.owner_token == "owner"
    assert record.lease_expires_at == NOW + timedelta(seconds=60)
    session.flush.assert_awaited_once()
    stmt = session.execute.call_args_list[0].args[0].compile(dialect=postgresql.dialect())
    sql = str(stmt)
    assert "SKIP LOCKED" in sql and "FOR UPDATE OF workflow_jobs" in sql and "LIMIT" in sql
    assert TENANT in stmt.params.values() and "foundation_diagnostic" in stmt.params.values()
    assert "cancel_requested IS false" in sql and "owner_token IS NULL" in sql
    assert workspace.check_workspace_access.await_args.kwargs["required_level"] == "edit"


@pytest.mark.parametrize(
    "bad", ["workspace", "agent", "thread", "history", "checkpoint", "lease", "tenant"]
)
async def test_invalid_dispatch_references_flag_review_without_claim(bad):
    record = row()
    if bad == "workspace":
        record.workspace_id = None
    if bad == "agent":
        record.agent_session_id = None
    if bad == "thread":
        record.thread_id = "other:thread"
    if bad == "history":
        record.event_sequence = 1
    if bad == "checkpoint":
        record.checkpoint_id = "cp_old"
    if bad == "lease":
        record.lease_expires_at = NOW - timedelta(seconds=10)
    if bad == "tenant":
        record.tenant_id = uuid.UUID(int=99)
    db, session = db_for([record])
    assert await WorkflowRepository(db).claim_next_diagnostic(str(TENANT), "owner") is None
    assert record.status == "queued" and record.owner_token is None
    assert record.error_message == "dispatch_reference_review_required"
    assert session.execute.await_count == 1


@pytest.mark.parametrize("role", [None, "read_only_auditor"])
async def test_revoked_worker_actor_cannot_dispatch(role):
    record = row()
    db, _ = db_for([record], agent(), role)
    assert await WorkflowRepository(db).claim_next_diagnostic(str(TENANT), "owner") is None
    assert (
        record.owner_token is None and record.error_message == "dispatch_reference_review_required"
    )


async def test_commit_failure_is_not_successful_dispatch(monkeypatch):
    import app.repositories.workflow_repo as module

    db, _ = db_for([row()], agent(), "founder", NOW, fail_commit=True)
    workspace = MagicMock()
    workspace.check_workspace_access = AsyncMock()
    monkeypatch.setattr(module, "WorkspaceRepository", lambda *args: workspace)
    with pytest.raises(RuntimeError, match="SYNTHETIC_COMMIT_FAILURE"):
        await WorkflowRepository(db).claim_next_diagnostic(str(TENANT), "owner")


async def test_empty_tenant_queue_is_not_a_global_scan():
    db, session = db_for([])
    assert await WorkflowRepository(db).claim_next_diagnostic(str(TENANT), "owner") is None
    assert session.execute.await_count == 1


@pytest.mark.parametrize("checkpoint", [None, "cp_obsolete"])
async def test_approval_checkpoint_comparison_is_inside_claim_lock(checkpoint):
    record = row(status="awaiting_hitl", checkpoint_id="cp_current")
    db, session = db_for(record)
    with pytest.raises(ConflictError):
        await WorkflowRepository(db).claim(
            str(TENANT), "job_dispatch", "owner", resume=True, expected_checkpoint_id=checkpoint
        )
    assert record.status == "awaiting_hitl" and record.owner_token is None
    assert session.execute.await_count == 1


@pytest.mark.parametrize("status", ["running", "completed", "cancelled", "failed"])
async def test_api_loses_claim_race_without_overwriting_owner(status):
    record = row(status=status, owner_token="worker")
    db, session = db_for(record)
    with pytest.raises(ConflictError):
        await WorkflowRepository(db).claim(str(TENANT), "job_dispatch", "api")
    assert record.status == status and record.owner_token == "worker"
    session.flush.assert_not_awaited()


@pytest.mark.parametrize(
    "status,cancel,expired,action",
    [
        ("queued", False, False, "dispatch_after_current_authorization"),
        ("running", False, False, "wait_for_owner"),
        ("running", False, True, "manual_review"),
        ("running", True, True, "manual_review"),
        ("completed", False, False, "none"),
        ("failed", False, False, "none"),
        ("cancelled", False, False, "none"),
    ],
)
def test_diagnostic_recovery_matrix(status, cancel, expired, action):
    record = row(status=status, cancel_requested=cancel)
    if status == "running":
        record.owner_token = "owner"
        record.lease_expires_at = NOW + timedelta(seconds=-1 if expired else 30)
    result = assess_recovery(record, NOW)
    assert result["action"] == action and result["automatic_resume"] is False
    assert record.status == status


@pytest.mark.parametrize(
    "problem", ["missing", "advanced", "identity", "phase", "cancel", "queued", "owned"]
)
def test_setup_divergence_never_auto_replays(problem):
    record = row(workflow_type="dubai_company_setup", status="awaiting_hitl", checkpoint_id="cp1")
    graph = {"tenant_id": str(TENANT), "session_id": "session_d", "phase": "HITL_GATE_1"}
    reference = {"checkpoint_id": "cp1", "gate": {"gate_id": "g1"}}
    if problem == "missing":
        reference = {}
    if problem == "advanced":
        reference["checkpoint_id"] = "cp2"
    if problem == "identity":
        graph["tenant_id"] = "other"
    if problem == "phase":
        record.status = "completed"
    if problem == "cancel":
        record.cancel_requested = True
    if problem == "queued":
        record.status = "queued"
    if problem == "owned":
        record.owner_token = "owner"
    result = assess_recovery(record, NOW, graph=graph, reference=reference)
    assert result["action"] in {"manual_review", "wait_for_owner"}
    assert result["automatic_resume"] is False


def test_matching_current_gate_requires_explicit_human_decision():
    record = row(workflow_type="dubai_company_setup", status="awaiting_hitl", checkpoint_id="cp1")
    result = assess_recovery(
        record,
        NOW,
        graph={"tenant_id": str(TENANT), "session_id": "session_d", "phase": "HITL_GATE_1"},
        reference={"checkpoint_id": "cp1", "gate": {"gate_id": "g1"}},
    )
    assert result["action"] == "explicit_human_decision" and not result["automatic_resume"]


async def test_dispatch_reconstructs_only_diagnostic_references(monkeypatch):
    import app.workflows.engine as module
    from app.observability.langfuse_client import LangfuseObservabilityService
    from app.workflows.events import WorkflowEventBus

    monkeypatch.setattr(module, "DubaiBizNavigatorOrchestrator", MagicMock())
    repo = MagicMock(spec=WorkflowRepository)

    async def claim(tenant, owner):
        return row(status="running", owner_token=owner)

    repo.claim_next_diagnostic = AsyncMock(side_effect=claim)
    cfg = Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False)
    engine = module.AgentExecutionEngine(
        settings=cfg,
        event_bus=WorkflowEventBus(repo),
        repository=repo,
        observability=LangfuseObservabilityService(cfg),
    )
    engine._execute_durable = AsyncMock()
    assert await engine.dispatch_queued_diagnostic(str(TENANT)) is True
    args = engine._execute_durable.await_args
    assert args.args[0].input_payload == {} and args.kwargs["owner"]
    assert args.args[1] == engine._default_foundation_runner


async def test_worker_single_poll_and_shutdown(monkeypatch):
    import app.workers.runner as module

    monkeypatch.setattr(module, "touch_worker_heartbeat", lambda *args: None)
    worker = module.BackgroundWorkerRunner(
        settings=Settings(_env_file=None, ENVIRONMENT="testing"),
        observability=MagicMock(),
        database=MagicMock(),
    )
    engine = MagicMock()
    engine.dispatch_queued_diagnostic = AsyncMock(return_value=True)
    engine.shutdown = AsyncMock()
    worker._workflow_engine = engine
    await worker.run_workflow_dispatch(TENANT)
    engine.dispatch_queued_diagnostic.assert_awaited_once_with(str(TENANT))
    engine.shutdown.assert_awaited_once()
    assert worker._workflow_engine is None


async def test_worker_error_backoff_cancel_cleanup_and_safe_diagnostics(monkeypatch, caplog):
    import app.workers.runner as module

    worker = module.BackgroundWorkerRunner(
        settings=Settings(_env_file=None, ENVIRONMENT="testing"),
        observability=MagicMock(),
        database=MagicMock(),
    )
    worker.dispatch_workflow_once = AsyncMock(
        side_effect=RuntimeError("SYNTHETIC_PRIVATE_WORKER_ERROR")
    )
    worker.shutdown_workflows = AsyncMock()
    delays = []

    async def sleep(delay):
        delays.append(delay)
        raise asyncio.CancelledError

    monkeypatch.setattr(module.asyncio, "sleep", sleep)
    with pytest.raises(asyncio.CancelledError):
        await worker.run_workflow_dispatch(TENANT, repeat=True)
    assert delays == [10.0] and "SYNTHETIC_PRIVATE_WORKER_ERROR" not in caplog.text
    worker.shutdown_workflows.assert_awaited_once()


@pytest.mark.parametrize("environment", list(Environment))
@pytest.mark.parametrize("failure", ["database", "saver", "none"])
async def test_startup_fails_closed_only_for_deployment(environment, failure, monkeypatch):
    import app.main as module

    settings = SimpleNamespace(
        ENVIRONMENT=environment,
        APP_VERSION="test",
        LANGSMITH_TRACING="false",
        LANGSMITH_OTEL_ENABLED="false",
    )
    container = MagicMock()
    container.database.ping = AsyncMock(return_value=failure != "database")
    container.database.dispose = AsyncMock()
    container.checkpointer_manager.startup = AsyncMock(
        side_effect=RuntimeError("SYNTHETIC_SDK_PRIVATE") if failure == "saver" else None
    )
    container.checkpointer_manager.shutdown = AsyncMock()
    container.execution_engine.shutdown = AsyncMock()
    monkeypatch.setattr(module, "build_container", lambda cfg: container)
    app = SimpleNamespace(state=SimpleNamespace(settings=settings))
    if environment in {Environment.STAGING, Environment.PRODUCTION} and failure != "none":
        with pytest.raises(RuntimeError, match="checkpoints"):
            async with module.lifespan(app):
                pytest.fail("Deployment started without saver")
    else:
        async with module.lifespan(app):
            pass
    container.execution_engine.shutdown.assert_awaited_once()
    container.checkpointer_manager.shutdown.assert_awaited_once()
    container.database.dispose.assert_awaited_once()


async def test_matching_checkpoint_claim_and_read_only_snapshot():
    record = row(status="awaiting_hitl", checkpoint_id="cp1")
    db, session = db_for(record, NOW)
    await WorkflowRepository(db).claim(
        str(TENANT), "job_dispatch", "owner", resume=True, expected_checkpoint_id="cp1"
    )
    assert record.status == "running" and record.owner_token == "owner"
    session.flush.assert_awaited_once()
    read_db, read_session = db_for(record, NOW)
    snapshot, clock = await WorkflowRepository(read_db).recovery_snapshot(
        str(TENANT), "job_dispatch"
    )
    assert snapshot is record and clock == NOW
    read_session.flush.assert_not_awaited()
    read_session.add.assert_not_called()


async def test_worker_cli_requires_explicit_tenant_before_configuration(monkeypatch):
    import app.workers.runner as module

    monkeypatch.setattr("sys.argv", ["worker", "--task", "workflow_dispatch"])
    monkeypatch.setattr(
        module, "get_settings", lambda: pytest.fail("Configuration loaded before tenant validation")
    )
    with pytest.raises(SystemExit) as caught:
        await module.main()
    assert caught.value.code == 2


async def test_invalid_worker_tenant_cannot_initialize_engine():
    from app.workers.runner import BackgroundWorkerRunner

    worker = BackgroundWorkerRunner(
        settings=Settings(_env_file=None, ENVIRONMENT="testing"),
        observability=MagicMock(),
        database=MagicMock(),
    )
    with pytest.raises(ValueError):
        await worker.dispatch_workflow_once("not-a-uuid")
    assert worker._workflow_engine is None


async def test_foundation_assessment_does_not_read_or_mutate_graph():
    from app.services.execution_service import ExecutionService

    engine = MagicMock()
    engine.repository.authorize = AsyncMock()
    engine.repository.recovery_snapshot = AsyncMock(return_value=(row(), NOW))
    service = ExecutionService(engine=engine, event_bus=MagicMock())
    result = await service.recovery_assessment(
        tenant_id=str(TENANT),
        job_id="job_dispatch",
        user_id=str(uuid.UUID(int=15)),
        user_role="founder",
    )
    assert result["action"] == "dispatch_after_current_authorization"
    assert "owner_token" not in result and "lease_expires_at" not in result
    engine.orchestrator.get_state.assert_not_called()
    engine.repository.authorize.assert_awaited_once()


async def test_terminal_sse_status_header_is_informational_snapshot():
    from app.api.v1.endpoints.stream import stream_workflow_job_events

    service = MagicMock()
    service.get_workflow_status = AsyncMock(return_value=SimpleNamespace(status="completed"))
    service.validate_event_cursor = AsyncMock()
    response = await stream_workflow_job_events(
        "job_dispatch",
        last_event_id="job_dispatch:2",
        auth=SimpleNamespace(tenant_id=TENANT, user_id=uuid.UUID(int=15), role="founder"),
        service=service,
    )
    assert response.headers["X-Workflow-Status"] == "completed"
    assert service.validate_event_cursor.await_args.kwargs["cursor"] == "job_dispatch:2"


def test_pending_gate_with_terminal_graph_requires_manual_review():
    record = row(status="awaiting_hitl", workflow_type="dubai_company_setup", checkpoint_id="cp1")
    result = assess_recovery(
        record,
        NOW,
        graph={"tenant_id": str(TENANT), "session_id": "session_d", "phase": "COMPLETED"},
        reference={"checkpoint_id": "cp1", "gate": {"gate_id": "g1"}},
    )
    assert result["action"] == "manual_review"


@pytest.mark.parametrize(
    ("events", "status", "expected"),
    [
        ([], "completed", "completed"),
        ([object()], "completed", None),
        ([], "running", None),
        ([], "awaiting_hitl", "awaiting_hitl"),
    ],
)
async def test_drained_marker_requires_exhausted_closed_journal(events, status, expected):
    from app.services.execution_service import ExecutionService

    engine = MagicMock()
    engine.repository.authorize = AsyncMock()
    engine.repository.page = AsyncMock(return_value=(events, status))
    service = ExecutionService(engine=engine, event_bus=MagicMock())
    result = await service.drained_stream_status(
        tenant_id=str(TENANT),
        job_id="job_dispatch",
        cursor="job_dispatch:2",
        user_id=str(uuid.UUID(int=15)),
        user_role="founder",
    )
    assert result == expected
    engine.repository.authorize.assert_awaited_once()
    assert engine.repository.page.await_args.kwargs["limit"] == 1


async def test_sse_route_checks_last_delivered_cursor_before_drained_comment():
    from app.api.v1.endpoints.stream import stream_workflow_job_events

    async def history(**kwargs):
        yield SimpleNamespace(
            event_id="job_dispatch:3",
            model_dump_json=lambda: '{"status":"completed"}',
            event_type="stream_complete",
        )

    service = MagicMock()
    service.get_workflow_status = AsyncMock(return_value=SimpleNamespace(status="completed"))
    service.validate_event_cursor = AsyncMock()
    service.stream_workflow_events = history
    service.drained_stream_status = AsyncMock(return_value="completed")
    response = await stream_workflow_job_events(
        "job_dispatch",
        last_event_id="job_dispatch:1",
        auth=SimpleNamespace(tenant_id=TENANT, user_id=uuid.UUID(int=15), role="founder"),
        service=service,
    )
    chunks = [chunk async for chunk in response.body_iterator]
    assert chunks[-1] == ": workflow-drained=completed\n\n"
    assert "job_dispatch:3" in chunks[0]
    assert service.drained_stream_status.await_args.kwargs["cursor"] == "job_dispatch:3"
