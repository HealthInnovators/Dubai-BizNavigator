"""Negative authorization and transaction contracts; no PostgreSQL/RLS execution."""

import uuid
from contextlib import asynccontextmanager
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.dialects import postgresql

from app.core.exceptions import AuthorizationError, NotFoundError
from app.core.security import AuthContext
from app.repositories.identity_repo import IdentityRepository
from app.repositories.workspace_repo import WorkspaceRepository

TENANT = uuid.UUID(int=201)
USER = uuid.UUID(int=202)
WORKSPACE = uuid.UUID(int=203)
AUTH = AuthContext(USER, TENANT, "founder", "synthetic-jti")


@asynccontextmanager
async def scoped(*args):
    yield MagicMock()


async def test_foreign_workspace_lookup_uses_tenant_filter_and_rejects():
    db = MagicMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = None
    db.execute = AsyncMock(return_value=result)
    with pytest.raises(NotFoundError):
        await WorkspaceRepository(db, TENANT).check_workspace_access(
            workspace_id=WORKSPACE, user_id=USER, role_name="founder"
        )
    compiled = db.execute.call_args.args[0].compile(dialect=postgresql.dialect())
    assert TENANT in compiled.params.values() and WORKSPACE in compiled.params.values()
    assert "tenant_id" in str(compiled)


async def test_artifact_only_share_cannot_read_workspace_gate_state(monkeypatch):
    from app.api.v1.endpoints import workspaces

    repo = MagicMock()
    repo.check_workspace_access = AsyncMock(
        return_value=(
            SimpleNamespace(current_gate_state={"synthetic": "private"}),
            "shared_artifacts_only",
        )
    )
    monkeypatch.setattr(workspaces, "WorkspaceRepository", lambda *a: repo)
    with pytest.raises(AuthorizationError):
        await workspaces.get_workspace(
            WORKSPACE, AUTH, SimpleNamespace(database=SimpleNamespace(tenant_session=scoped))
        )


@pytest.mark.parametrize("write", [False, True])
async def test_artifact_share_cannot_access_workspace_memory(monkeypatch, write):
    from app.api.v1.endpoints import memory

    repo = MagicMock()
    repo.check_workspace_access = AsyncMock(return_value=(object(), "shared_artifacts_only"))
    monkeypatch.setattr(memory, "WorkspaceRepository", lambda *a: repo)
    with pytest.raises(AuthorizationError):
        await memory._authorize_memory_workspace(
            SimpleNamespace(database=SimpleNamespace(tenant_session=scoped)),
            AUTH,
            WORKSPACE,
            write=write,
        )
    assert repo.check_workspace_access.await_args.kwargs["required_level"] == (
        "edit" if write else "view"
    )


async def test_current_role_query_enforces_active_org_tenant_user_and_verification():
    first = MagicMock()
    first.scalar_one_or_none.return_value = object()
    second = MagicMock()
    second.scalar_one_or_none.return_value = None
    db = MagicMock()
    db.execute = AsyncMock(side_effect=[first, second])
    assert (
        await IdentityRepository(db).resolve_active_session_role(
            tenant_id=TENANT, user_id=USER, jti="synthetic", require_email_verified=True
        )
        is None
    )
    stmt = db.execute.call_args.args[0].compile(dialect=postgresql.dialect())
    sql = str(stmt)
    assert (
        "organizations.status" in sql
        and "users.tenant_id" in sql
        and "email_verified IS true" in sql
    )
    assert "active" in stmt.params.values() and USER in stmt.params.values()


@pytest.mark.parametrize("role", ["founder", "read_only_auditor", "legal_reviewer"])
def test_non_admin_cannot_assign_platform_admin(role):
    from app.core.rbac import assert_can_assign_role

    with pytest.raises(AuthorizationError):
        assert_can_assign_role(role, "platform_admin")


@pytest.mark.parametrize("failed", [False, True])
async def test_tenant_context_flushes_before_clear_or_rolls_back(failed):
    from app.database.session import DatabaseManager

    events = []
    session = MagicMock()

    async def execute(stmt, *args):
        events.append("clear" if "'', true" in str(stmt) else "bind")

    async def flush():
        events.append("flush")

    session.execute = AsyncMock(side_effect=execute)
    session.flush = AsyncMock(side_effect=flush)

    @asynccontextmanager
    async def transaction():
        try:
            yield
        except Exception:
            events.append("rollback")
            raise
        else:
            events.append("commit")

    @asynccontextmanager
    async def factory():
        yield session

    session.begin = transaction
    db = DatabaseManager.__new__(DatabaseManager)
    db.session_factory = factory
    try:
        async with db.tenant_session(TENANT):
            events.append("use")
            if failed:
                raise AuthorizationError("synthetic rollback")
    except AuthorizationError:
        assert failed
    assert events == (
        ["bind", "use", "rollback"] if failed else ["bind", "use", "flush", "clear", "commit"]
    )


@pytest.mark.parametrize("scope", ["owner", "shared_workspace", "org_admin"])
async def test_authorized_memory_workspace_access_preserved(monkeypatch, scope):
    from app.api.v1.endpoints import memory

    repo = MagicMock()
    repo.check_workspace_access = AsyncMock(return_value=(object(), scope))
    monkeypatch.setattr(memory, "WorkspaceRepository", lambda *a: repo)
    await memory._authorize_memory_workspace(
        SimpleNamespace(database=SimpleNamespace(tenant_session=scoped)),
        AUTH,
        WORKSPACE,
        write=True,
    )


async def test_personal_memory_without_workspace_does_not_invent_scope():
    from app.api.v1.endpoints.memory import _authorize_memory_workspace

    database = MagicMock()
    await _authorize_memory_workspace(SimpleNamespace(database=database), AUTH, None)
    database.tenant_session.assert_not_called()


@pytest.mark.parametrize("operation", ["update", "delete"])
async def test_foreign_user_memory_mutation_is_denied(operation):
    from app.repositories.memory_repo import MemoryGovernanceRepository

    rec = SimpleNamespace(user_id=uuid.UUID(int=999), workspace_id=WORKSPACE)
    result = MagicMock()
    result.scalar_one_or_none.return_value = rec
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    db.flush = AsyncMock()
    repo = MemoryGovernanceRepository(db, TENANT)
    with pytest.raises(AuthorizationError):
        if operation == "update":
            await repo.update_memory_record(
                user_id=USER,
                role_name="founder",
                memory_id=uuid.UUID(int=204),
                content_redacted="Synthetic",
                relevance_score=0.9,
            )
        else:
            await repo.soft_delete_memory_record(
                user_id=USER, role_name="founder", memory_id=uuid.UUID(int=204)
            )
    db.flush.assert_not_awaited()


@pytest.mark.parametrize("operation", ["update", "delete"])
async def test_revoked_workspace_prevents_owned_memory_mutation(monkeypatch, operation):
    from app.repositories.memory_repo import MemoryGovernanceRepository

    rec = SimpleNamespace(user_id=USER, workspace_id=WORKSPACE)
    result = MagicMock()
    result.scalar_one_or_none.return_value = rec
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    db.flush = AsyncMock()
    repo = MemoryGovernanceRepository(db, TENANT)
    repo.assert_workspace_access = AsyncMock(
        side_effect=AuthorizationError("Synthetic revoked grant")
    )
    with pytest.raises(AuthorizationError):
        if operation == "update":
            await repo.update_memory_record(
                user_id=USER,
                role_name="founder",
                memory_id=uuid.UUID(int=204),
                content_redacted="Synthetic",
                relevance_score=0.9,
            )
        else:
            await repo.soft_delete_memory_record(
                user_id=USER, role_name="founder", memory_id=uuid.UUID(int=204)
            )
    db.flush.assert_not_awaited()
    assert repo.assert_workspace_access.await_args.kwargs["workspace_id"] == WORKSPACE


async def test_unfiltered_memory_search_still_filters_current_workspace_access():
    from app.repositories.memory_repo import MemoryGovernanceRepository

    db = MagicMock()
    result = MagicMock()
    result.scalars.return_value.all.return_value = []
    db.execute = AsyncMock(return_value=result)
    repo = MemoryGovernanceRepository(db, TENANT)
    repo.append_audit = AsyncMock()
    assert (
        await repo.search_active_records(
            user_id=USER, role_name="founder", query="", workspace_id=None, category=None, limit=10
        )
        == []
    )
    sql = str(db.execute.call_args.args[0].compile(dialect=postgresql.dialect()))
    assert "workspace_shares.artifact_id IS NULL" in sql
    assert "workspaces.tenant_id" in sql and "workspace_shares.expires_at" in sql
    assert "memory_records.user_id" in sql


async def test_artifact_only_cannot_access_workflow_recovery_or_event_history(monkeypatch):
    import app.repositories.workflow_repo as module
    from app.repositories.workflow_repo import WorkflowRepository

    row = SimpleNamespace(workspace_id=WORKSPACE)
    repo = WorkflowRepository(MagicMock())
    repo._row = AsyncMock(return_value=row)
    repo.database.tenant_session = scoped
    ws = MagicMock()
    ws.check_workspace_access = AsyncMock(return_value=(object(), "shared_artifacts_only"))
    monkeypatch.setattr(module, "WorkspaceRepository", lambda *a: ws)
    with pytest.raises(AuthorizationError):
        await repo.authorize(str(TENANT), "job_synthetic", str(USER), "founder")


@pytest.mark.parametrize(
    "provider,payload",
    [
        ("corporate_banking", {"hitl_approved": True}),
        ("email_notifications", {"kind": "password_reset"}),
        ("synthetic", {"tenant_id": str(uuid.UUID(int=999))}),
    ],
)
async def test_generic_integration_rejects_untrusted_execution_authority(provider, payload):
    from app.api.v1.endpoints.integrations import execute_integration_connector
    from app.schemas.integrations import ExecuteIntegrationRequest

    connector = MagicMock()
    connector.execute = AsyncMock()
    container = SimpleNamespace(
        integration_registry=SimpleNamespace(get_connector=lambda key: connector)
    )
    with pytest.raises(AuthorizationError):
        await execute_integration_connector(
            provider,
            ExecuteIntegrationRequest(payload=payload, idempotency_key=str(uuid.uuid4())),
            AUTH,
            container,
        )
    connector.execute.assert_not_awaited()


async def test_connector_cache_key_is_scoped_to_authenticated_tenant():
    from app.api.v1.endpoints.integrations import execute_integration_connector
    from app.schemas.integrations import ExecuteIntegrationRequest

    connector = MagicMock()
    connector.request_model.model_fields = {}
    connector.execute = AsyncMock(return_value=SimpleNamespace(model_dump=lambda **kwargs: {}))
    container = SimpleNamespace(
        integration_registry=SimpleNamespace(get_connector=lambda key: connector),
        settings=SimpleNamespace(INTEGRATION_ENVIRONMENT="sandbox"),
    )
    # Validate the route operation through its real Pydantic response using valid metadata.
    from app.integrations.metadata import ProviderAvailabilityRecord

    connector.availability_metadata.return_value = ProviderAvailabilityRecord(
        provider_key="synthetic",
        provider_name="Synthetic",
        category="document_storage",
        environment="sandbox",
        integration_status="configured",
        api_availability="sandbox_api_only",
        authentication_type="aws_sigv4",
        api_documentation_url="https://example.invalid/api",
        sandbox_availability=True,
        production_availability=False,
        supported_operations=[],
    )
    request = ExecuteIntegrationRequest(payload={}, idempotency_key=str(uuid.uuid4()))
    await execute_integration_connector("synthetic", request, AUTH, container)
    a = connector.execute.await_args.kwargs["idempotency_key"]
    await execute_integration_connector(
        "synthetic",
        request,
        AuthContext(USER, uuid.UUID(int=888), "founder", "synthetic"),
        container,
    )
    b = connector.execute.await_args.kwargs["idempotency_key"]
    assert a != b and uuid.UUID(a).version == 4


@pytest.mark.parametrize("role", ["organization_admin", "compliance_advisor", "founder"])
async def test_global_webhook_records_require_platform_permission(role):
    from httpx import ASGITransport, AsyncClient

    from app.api.deps import get_auth_context, get_container
    from app.core.config import Settings
    from app.main import create_app

    app = create_app(Settings(_env_file=None, ENVIRONMENT="testing", LANGFUSE_ENABLED=False))
    container = SimpleNamespace(database=MagicMock())
    app.dependency_overrides[get_auth_context] = lambda: AuthContext(
        USER, TENANT, role, "synthetic"
    )
    app.dependency_overrides[get_container] = lambda: container
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/api/v1/integrations/webhooks/events")
    assert response.status_code == 403
    container.database.system_session.assert_not_called()


async def test_membership_changes_lock_the_active_organization():
    result = MagicMock()
    result.scalar_one_or_none.return_value = TENANT
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    await IdentityRepository(db)._lock_membership_changes(TENANT)
    stmt = db.execute.call_args.args[0]
    assert stmt._for_update_arg is not None
    compiled = stmt.compile(dialect=postgresql.dialect())
    assert "active" in compiled.params.values() and TENANT in compiled.params.values()


async def test_invitation_acceptance_locks_consumption_row():
    result = MagicMock()
    result.first.return_value = None
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)
    from app.core.exceptions import AuthenticationError

    with pytest.raises(AuthenticationError):
        await IdentityRepository(db).accept_invitation(
            tenant_id=TENANT,
            invitation_id=uuid.UUID(int=205),
            full_name="Synthetic",
            password_hash_override="SYNTHETIC_HASH",
        )
    compiled = db.execute.call_args.args[0].compile(dialect=postgresql.dialect())
    assert "FOR UPDATE OF organization_invitations" in str(compiled)


@pytest.mark.parametrize("operation", ["search", "context"])
async def test_memory_endpoint_cannot_bypass_workspace_guard(monkeypatch, operation):
    from app.api.v1.endpoints import memory

    repo = MagicMock()
    repo.check_workspace_access = AsyncMock(
        side_effect=AuthorizationError("Synthetic revoked workspace")
    )
    monkeypatch.setattr(memory, "WorkspaceRepository", lambda *a: repo)
    service = SimpleNamespace(
        search_memories_with_status=AsyncMock(), retrieve_workspace_context=AsyncMock()
    )
    container = SimpleNamespace(
        database=SimpleNamespace(tenant_session=scoped), memory_service=service
    )
    with pytest.raises(AuthorizationError):
        if operation == "search":
            await memory.search_memory_records(
                query="",
                category=None,
                workspace_id=WORKSPACE,
                limit=1,
                auth=AUTH,
                container=container,
            )
        else:
            await memory.get_workspace_memory_context(
                workspace_id=WORKSPACE, auth=AUTH, container=container
            )
    service.search_memories_with_status.assert_not_awaited()
    service.retrieve_workspace_context.assert_not_awaited()
