"""External API Registry, Health Monitoring, Execution, & Webhook endpoints."""

from __future__ import annotations

import hashlib
import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy import select

from app.api.deps import AppContainer, get_container, require_permission
from app.core.exceptions import AuthorizationError, ValidationError
from app.core.rbac import PermissionCode
from app.core.security import AuthContext
from app.integrations.framework import validate_uuid4_idempotency_key
from app.integrations.metadata import IntegrationHealthSnapshot, ProviderAvailabilityRecord
from app.integrations.webhooks import IntegrationWebhookProcessor
from app.models.integrations import IntegrationWebhookEvent
from app.repositories.workspace_repo import WorkspaceRepository
from app.schemas.integrations import (
    ExecuteIntegrationRequest,
    ExecuteIntegrationResponse,
    IntegrationHealthSweepResponse,
    ProviderDetailResponse,
    WebhookEventSummary,
    WebhookReceiptResponse,
)

router = APIRouter(prefix="/integrations", tags=["External Integrations & Webhooks"])


@router.get("", response_model=list[ProviderAvailabilityRecord])
async def list_registered_integrations(
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> list[ProviderAvailabilityRecord]:
    """List all 10 external provider connectors and their honest API availability metadata."""
    _ = auth
    return container.integration_registry.list_availability()


@router.get("/webhooks/events", response_model=list[WebhookEventSummary])
async def list_webhook_events(
    provider_key: str | None = None,
    auth: AuthContext = Depends(require_permission(PermissionCode.PLATFORM_MANAGE)),
    container: AppContainer = Depends(get_container),
) -> list[WebhookEventSummary]:
    """Inspect audited webhook delivery logs cleanly."""
    _ = auth
    async with container.database.system_session() as sys_session:
        stmt = select(IntegrationWebhookEvent).order_by(IntegrationWebhookEvent.received_at.desc())
        if provider_key is not None:
            stmt = stmt.where(IntegrationWebhookEvent.provider_key == provider_key)
        rows = (await sys_session.execute(stmt.limit(50))).scalars().all()
        return [
            WebhookEventSummary(
                id=r.id,
                provider_key=r.provider_key,
                external_event_id=r.external_event_id,
                idempotency_key=r.idempotency_key,
                signature_valid=r.signature_valid,
                processing_status=r.processing_status,
                event_type=r.event_type,
                payload_sanitized_json=r.payload_sanitized_json,
                received_at=r.received_at,
            )
            for r in rows
        ]


@router.post("/health-check-all", response_model=IntegrationHealthSweepResponse)
async def run_all_integration_health_checks(
    auth: AuthContext = Depends(require_permission(PermissionCode.COMPLIANCE_REVIEW)),
    container: AppContainer = Depends(get_container),
) -> IntegrationHealthSweepResponse:
    """Execute connectivity/readiness checks across every registered external provider."""
    _ = auth
    async with container.database.system_session() as sys_session:
        results = await container.integration_registry.run_all_health_checks(session=sys_session)
    healthy_count = sum(1 for r in results if r.healthy)
    return IntegrationHealthSweepResponse(
        environment=container.settings.INTEGRATION_ENVIRONMENT,
        checked_at=datetime.now(UTC),
        total_providers=len(results),
        healthy_count=healthy_count,
        unhealthy_count=len(results) - healthy_count,
        results=results,
    )


@router.get("/{provider_key}", response_model=ProviderDetailResponse)
async def get_integration_provider_detail(
    provider_key: str,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKSPACE_READ)),
    container: AppContainer = Depends(get_container),
) -> ProviderDetailResponse:
    """Inspect provider API availability details and manual portal handoff workflow if applicable."""
    _ = auth
    conn = container.integration_registry.get_connector(provider_key)
    return ProviderDetailResponse(
        availability=conn.availability_metadata(),
        manual_workflow_guide=conn.manual_workflow_guide(),
    )


@router.post("/{provider_key}/health-check", response_model=IntegrationHealthSnapshot)
async def check_single_integration_health(
    provider_key: str,
    auth: AuthContext = Depends(require_permission(PermissionCode.COMPLIANCE_REVIEW)),
    container: AppContainer = Depends(get_container),
) -> IntegrationHealthSnapshot:
    """Run health probe for a single external integration and record timestamp in DB."""
    _ = auth
    async with container.database.system_session() as sys_session:
        return await container.integration_registry.run_health_check(
            provider_key, session=sys_session
        )


@router.post("/{provider_key}/execute", response_model=ExecuteIntegrationResponse)
async def execute_integration_connector(
    provider_key: str,
    payload: ExecuteIntegrationRequest,
    auth: AuthContext = Depends(require_permission(PermissionCode.WORKFLOW_EXECUTE)),
    container: AppContainer = Depends(get_container),
) -> ExecuteIntegrationResponse:
    """Execute a validated provider operation cleanly or receive manual portal fallback guide."""
    conn = container.integration_registry.get_connector(provider_key)
    idem_key = validate_uuid4_idempotency_key(payload.idempotency_key)
    data = dict(payload.payload)
    if provider_key == "corporate_banking":
        raise AuthorizationError(
            "Banking execution requires a checkpoint-bound approval path; generic dispatch is unavailable."
        )
    if (
        provider_key == "email_notifications"
        and data.get("kind", "compliance_reminder") != "compliance_reminder"
    ):
        raise AuthorizationError("Authentication email requires an account lifecycle operation.")
    if "tenant_id" in data and str(data["tenant_id"]) != str(auth.tenant_id):
        raise AuthorizationError("Integration tenant scope does not match authentication.")
    if "tenant_id" in conn.request_model.model_fields:
        data["tenant_id"] = str(auth.tenant_id)
    if "workspace_id" in data:
        try:
            workspace_id = uuid.UUID(str(data["workspace_id"]))
        except ValueError:
            raise ValidationError("A valid authorized workspace is required.") from None
        async with container.database.tenant_session(auth.tenant_id) as session:
            await WorkspaceRepository(session, auth.tenant_id).check_workspace_access(
                workspace_id=workspace_id,
                user_id=auth.user_id,
                role_name=auth.role,
                required_level="edit",
            )
    # Namespace the connector's process-local cache/remote request key by authenticated tenant.
    scoped_key = str(
        uuid.UUID(
            bytes=hashlib.sha256((str(auth.tenant_id) + ":" + idem_key).encode()).digest()[:16],
            version=4,
        )
    )
    result = await conn.execute(data, idempotency_key=scoped_key)
    return ExecuteIntegrationResponse(
        provider_key=provider_key,
        environment=container.settings.INTEGRATION_ENVIRONMENT,
        idempotency_key=idem_key,
        result=result.model_dump(mode="json"),
        availability=conn.availability_metadata(),
    )


@router.post("/webhooks/{provider_key}", response_model=WebhookReceiptResponse)
async def receive_external_provider_webhook(
    provider_key: str,
    request: Request,
    x_webhook_signature: str | None = Header(default=None, alias="X-Webhook-Signature"),
    x_webhook_timestamp: str | None = Header(default=None, alias="X-Webhook-Timestamp"),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    container: AppContainer = Depends(get_container),
) -> WebhookReceiptResponse:
    """Verify HMAC-SHA256 webhook signature BEFORE processing callback payload."""
    raw_body = await request.body()
    processor = IntegrationWebhookProcessor(
        secrets=container.secrets_manager,
        environment=container.settings.INTEGRATION_ENVIRONMENT,
    )
    async with container.database.system_session() as sys_session:
        return await processor.handle_webhook(
            session=sys_session,
            provider_key=provider_key,
            raw_body=raw_body,
            signature_header=x_webhook_signature,
            timestamp_header=x_webhook_timestamp,
            idempotency_key_header=idempotency_key,
        )
