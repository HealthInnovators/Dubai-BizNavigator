"""Dependency injection providers, verified JWT tenant auth, RBAC, and runtime container."""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.auth_rate_limit import AuthRateLimiter
from app.core.config import Settings
from app.core.exceptions import AuthenticationError, AuthorizationError
from app.core.oidc import ConfiguredOIDCVerifier
from app.core.rbac import PermissionCode, has_permission
from app.core.security import AuthContext, decode_access_token
from app.database.session import DatabaseManager
from app.guardrails.nemo_adapter import NemoGuardrailsAdapter
from app.guardrails.port import GuardrailsPort
from app.integrations.email import EmailDeliveryPort, build_email_delivery
from app.integrations.registry import IntegrationRegistry
from app.integrations.secrets import SecretsManagerPort, build_secrets_manager
from app.integrations.storage import S3ObjectStorageService
from app.memory.mem0_service import Mem0MemoryService
from app.observability.langfuse_client import LangfuseObservabilityService
from app.repositories.identity_repo import IdentityRepository
from app.repositories.workflow_repo import WorkflowRepository
from app.services.execution_service import ExecutionService
from app.workflows.checkpointer import (
    AuthorizedCheckpointerService,
    PostgresCheckpointerManager,
)
from app.workflows.engine import AgentExecutionEngine
from app.workflows.events import WorkflowEventBus

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class AppContainer:
    """Central dependency composition container owned by FastAPI lifespan."""

    settings: Settings
    database: DatabaseManager
    checkpointer_manager: PostgresCheckpointerManager
    authorized_checkpointer: AuthorizedCheckpointerService
    storage: S3ObjectStorageService
    memory_service: Mem0MemoryService
    guardrails: GuardrailsPort
    email_delivery: EmailDeliveryPort
    secrets_manager: SecretsManagerPort
    integration_registry: IntegrationRegistry
    oidc_verifier: ConfiguredOIDCVerifier
    observability: LangfuseObservabilityService
    event_bus: WorkflowEventBus
    execution_engine: AgentExecutionEngine
    execution_service: ExecutionService
    auth_rate_limiter: AuthRateLimiter | None = None


def build_container(
    settings: Settings,
    *,
    checkpointer: object | None = None,
) -> AppContainer:
    """Assemble modular monolith components respecting inward dependencies."""
    email_delivery = build_email_delivery(settings)
    database = DatabaseManager(settings)
    checkpointer_manager = PostgresCheckpointerManager(settings)
    authorized_checkpointer = AuthorizedCheckpointerService(
        db=database,
        checkpointer_manager=checkpointer_manager,
    )
    storage = S3ObjectStorageService(settings)
    observability = LangfuseObservabilityService(settings=settings)
    memory_service = Mem0MemoryService(settings=settings, database=database)
    guardrails: GuardrailsPort = NemoGuardrailsAdapter(
        settings=settings,
        database=database,
        metrics=observability.metrics,
    )
    secrets_manager = build_secrets_manager(settings)
    integration_registry = IntegrationRegistry(
        settings=settings,
        secrets=secrets_manager,
        storage=storage,
        email_delivery=email_delivery,
    )
    oidc_verifier = ConfiguredOIDCVerifier(settings)
    # Database persistence is mandatory for application-composed workflow APIs,
    # including development. Direct test engines may explicitly use the local bus.
    workflow_repository = WorkflowRepository(database)
    event_bus = WorkflowEventBus(repository=workflow_repository)
    execution_engine = AgentExecutionEngine(
        settings=settings,
        event_bus=event_bus,
        observability=observability,
        memory_service=memory_service,
        guardrails=guardrails,
        checkpointer=checkpointer,
        repository=workflow_repository,
    )
    execution_service = ExecutionService(
        engine=execution_engine,
        event_bus=event_bus,
    )
    return AppContainer(
        settings=settings,
        database=database,
        checkpointer_manager=checkpointer_manager,
        authorized_checkpointer=authorized_checkpointer,
        storage=storage,
        memory_service=memory_service,
        guardrails=guardrails,
        email_delivery=email_delivery,
        secrets_manager=secrets_manager,
        integration_registry=integration_registry,
        oidc_verifier=oidc_verifier,
        observability=observability,
        event_bus=event_bus,
        execution_engine=execution_engine,
        execution_service=execution_service,
    )


def get_container(request: Request) -> AppContainer:
    """Retrieve the active AppContainer from FastAPI app state."""
    container: AppContainer = request.app.state.container
    return container


def get_execution_service(request: Request) -> ExecutionService:
    """Provide ExecutionService for workflow routes."""
    return get_container(request).execution_service


async def get_auth_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    container: AppContainer = Depends(get_container),
) -> AuthContext:
    """Verify JWT Bearer token, active DB session, and current organization RBAC role."""
    if credentials is None or not credentials.credentials:
        raise AuthenticationError("Missing Bearer authentication token.")

    claims = decode_access_token(credentials.credentials, container.settings)
    try:
        user_id = uuid.UUID(claims.sub)
        tenant_id = uuid.UUID(claims.tenant_id)
    except ValueError as exc:
        raise AuthenticationError("Malformed subject or tenant claim in JWT.") from exc

    async with container.database.tenant_session(tenant_id) as db_sess:
        identity_repo = IdentityRepository(db_sess)
        resolved_role = await identity_repo.resolve_active_session_role(
            tenant_id=tenant_id,
            user_id=user_id,
            jti=claims.jti,
            require_email_verified=container.settings.EMAIL_VERIFICATION_REQUIRED,
        )
        if resolved_role is None:
            raise AuthenticationError("Session is expired, revoked, or lacks membership.")

    return AuthContext(
        user_id=user_id,
        tenant_id=tenant_id,
        role=resolved_role,
        jti=claims.jti,
    )


def require_permission(
    permission: PermissionCode,
) -> Callable[[AuthContext], Awaitable[AuthContext]]:
    """FastAPI dependency enforcing RBAC permission grants for the verified principal."""

    async def _guard(auth: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if not has_permission(auth.role, permission):
            raise AuthorizationError(
                f"Role '{auth.role}' lacks required permission '{permission.value}'."
            )
        return auth

    return _guard


async def enforce_auth_rate_limit(
    request: Request, container: AppContainer = Depends(get_container)
) -> None:
    """Use ASGI peer; forwarded headers are never parsed here. Trust proxies at deployment."""
    if container.auth_rate_limiter is None:
        container.auth_rate_limiter = AuthRateLimiter(container.settings)
    await container.auth_rate_limiter.check(request.client.host if request.client else "unknown")
