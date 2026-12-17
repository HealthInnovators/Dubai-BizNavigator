"""Email Notification Provider Connector (SendGrid / SMTP / In-Memory Dev Sink)."""

from __future__ import annotations

import asyncio
from typing import Any

import httpx
from pydantic import BaseModel, Field

from app.core.config import Settings
from app.integrations.email import (
    DispatchedEmail,
    EmailDeliveryPort,
    InMemoryLoggingEmailDelivery,
    SMTPEmailDelivery,
)
from app.integrations.framework import BaseExternalConnector, ConnectorResilienceConfig
from app.integrations.metadata import ProviderAvailabilityRecord
from app.integrations.secrets import SecretsManagerPort


class EmailNotificationRequest(BaseModel):
    """Transactional email dispatch request cleanly masking tokens in logs."""

    recipient: str = Field(..., min_length=3, max_length=255)
    subject: str = Field(..., min_length=1, max_length=255)
    kind: str = Field(default="compliance_reminder")
    tenant_id: str = Field(..., min_length=1)
    reference_token: str = Field(default="")


class EmailNotificationResponse(BaseModel):
    """Normalized outbound notification receipt."""

    provider_key: str = "email_notifications"
    provider_backend: str
    accepted: bool = True
    message_id: str


class EmailNotificationConnector(
    BaseExternalConnector[EmailNotificationRequest, EmailNotificationResponse]
):
    """Connector wrapping SendGrid / SMTP / In-Memory transactional email delivery."""

    provider_key = "email_notifications"
    provider_name = "Email Notification Provider (Transactional / Reminders)"
    request_model = EmailNotificationRequest
    response_model = EmailNotificationResponse

    def __init__(
        self,
        *,
        settings: Settings,
        secrets: SecretsManagerPort,
        delivery: EmailDeliveryPort,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        super().__init__(
            secrets=secrets,
            environment=settings.INTEGRATION_ENVIRONMENT,
            config=ConnectorResilienceConfig(
                timeout_seconds=10.0,
                max_retries=0,
                requests_per_minute=settings.INTEGRATION_RATE_LIMIT_PER_MIN,
            ),
        )
        self._settings = settings
        self._delivery = delivery
        self._transport = transport

    def availability_metadata(self) -> ProviderAvailabilityRecord:
        has_sendgrid = self._secrets.has_secret("SENDGRID_API_KEY", environment=self.environment)
        return ProviderAvailabilityRecord(
            provider_key=self.provider_key,
            provider_name=self.provider_name,
            category="email_notifications",
            environment=self.environment,
            integration_status=("configured" if has_sendgrid else "connected_sandbox"),
            api_availability="public_api_available" if has_sendgrid else "sandbox_api_only",
            api_documentation_url="https://docs.sendgrid.com/api-reference/mail-send/mail-send",
            authentication_type="smtp_or_api_key",
            sandbox_availability=True,
            production_availability=isinstance(self._delivery, SMTPEmailDelivery),
            supported_operations=[
                "send_auth_verification",
                "send_password_reset",
                "send_compliance_reminder",
            ],
            last_successful_test=self.last_successful_test,
            known_limitations=[
                "Auth email uses the configured SMTP port; SendGrid HTTP transport is not composed for production.",
            ],
            circuit_state=self._breaker.state,
            last_error_classification=self.last_error_classification,
        )

    async def build_auth_headers(self) -> dict[str, str]:
        sg_key = self._secrets.get_secret("SENDGRID_API_KEY", environment=self.environment)
        if sg_key and sg_key.get_secret_value():
            return {"Authorization": f"Bearer {sg_key.get_secret_value()}"}
        return {}

    async def _dispatch(
        self,
        request: EmailNotificationRequest,
        *,
        headers: dict[str, str],
        idempotency_key: str,
    ) -> dict[str, Any] | EmailNotificationResponse:
        if (
            self._settings.EMAIL_PROVIDER == "sendgrid"
            and "Authorization" in headers
            and self._transport is not None
        ):
            async with httpx.AsyncClient(
                timeout=self.config.timeout_seconds, transport=self._transport
            ) as client:
                resp = await client.post(
                    "https://api.sendgrid.com/v3/mail/send",
                    headers=headers,
                    json={
                        "personalizations": [{"to": [{"email": request.recipient}]}],
                        "subject": request.subject,
                        "content": [{"type": "text/plain", "value": request.reference_token}],
                    },
                )
                resp.raise_for_status()
                return EmailNotificationResponse(
                    provider_backend="sendgrid",
                    message_id=f"sg-{idempotency_key[:12]}",
                )

        if request.kind == "compliance_reminder":
            await asyncio.to_thread(
                self._delivery.send_compliance_reminder,
                recipient=request.recipient,
                tenant_id=request.tenant_id,
                subject=request.subject,
                deadline_reference=request.reference_token or idempotency_key,
            )
        else:
            await asyncio.to_thread(
                self._delivery.send_auth_email,
                DispatchedEmail(
                    recipient=request.recipient,
                    kind="email_verification",
                    subject=request.subject,
                    token=request.reference_token or idempotency_key,
                    tenant_id=request.tenant_id,
                ),
            )
        return EmailNotificationResponse(
            provider_backend=self._settings.EMAIL_PROVIDER,
            message_id=f"mail-{idempotency_key[:12]}",
        )

    async def _probe_health(self) -> tuple[bool, str]:
        if isinstance(self._delivery, SMTPEmailDelivery):
            return True, "SMTP configured; live acceptance and delivery unverified"
        if isinstance(self._delivery, InMemoryLoggingEmailDelivery):
            return False, "Development/testing sink only; no external delivery"
        return False, "Transactional email unavailable"
