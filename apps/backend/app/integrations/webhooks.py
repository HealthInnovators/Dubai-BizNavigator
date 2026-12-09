"""HMAC-SHA256 verified webhook handler with replay/idempotency deduplication."""

from __future__ import annotations

import json
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger
from app.integrations.connectors.banking_partner import verify_hmac_sha256_signature
from app.integrations.framework import (
    ClassifiedIntegrationError,
    IntegrationErrorCategory,
    validate_uuid4_idempotency_key,
)
from app.integrations.secrets import SecretsManagerPort
from app.models.integrations import IntegrationWebhookEvent
from app.schemas.integrations import WebhookReceiptResponse

logger = get_logger("app.integrations.webhooks")

_SENSITIVE_WEBHOOK_KEYS = frozenset(
    {"secret", "token", "password", "iban", "passport_number", "authorization"}
)


def _redact_payload(data: Any) -> Any:
    if isinstance(data, dict):
        return {
            str(k): (
                "[REDACTED]"
                if any(s in str(k).lower() for s in _SENSITIVE_WEBHOOK_KEYS)
                else _redact_payload(v)
            )
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [_redact_payload(item) for item in data]
    return data


class IntegrationWebhookProcessor:
    """Verify HMAC-SHA256 webhook signatures strictly BEFORE processing any callback payload."""

    def __init__(self, *, secrets: SecretsManagerPort, environment: str = "sandbox") -> None:
        self._secrets = secrets
        self._environment = environment

    def resolve_webhook_secret(self, provider_key: str) -> str:
        """Resolve per-provider or global webhook signing secret from SecretsManagerPort."""
        provider_secret_key = f"{provider_key.upper()}_WEBHOOK_SECRET"
        sec = self._secrets.get_secret(provider_secret_key, environment=self._environment)
        if sec and sec.get_secret_value():
            return sec.get_secret_value()
        banking_sec = self._secrets.get_secret(
            "BANKING_WEBHOOK_SECRET", environment=self._environment
        )
        return banking_sec.get_secret_value() if banking_sec else ""

    async def handle_webhook(
        self,
        *,
        session: AsyncSession,
        provider_key: str,
        raw_body: bytes,
        signature_header: str | None,
        timestamp_header: str | None = None,
        idempotency_key_header: str | None = None,
    ) -> WebhookReceiptResponse:
        """Verify HMAC signature FIRST; reject tampering prior to parsing or acting on callback."""
        secret = self.resolve_webhook_secret(provider_key)
        now = datetime.now(UTC)
        sig_valid = verify_hmac_sha256_signature(
            secret=secret,
            raw_body=raw_body,
            signature_header=signature_header,
            timestamp_header=timestamp_header,
        )

        if not sig_valid:
            # Record failed/rejected security event without trusting or acting on unverified payload
            rejected_row = IntegrationWebhookEvent(
                provider_key=provider_key,
                external_event_id=f"unverified-{uuid.uuid4()}",
                idempotency_key=validate_uuid4_idempotency_key(None),
                signature_valid=False,
                processing_status="rejected_invalid_signature",
                event_type="unverified",
                payload_sanitized_json={},
                error_message="HMAC-SHA256 webhook signature missing or invalid.",
                received_at=now,
            )
            session.add(rejected_row)
            await session.flush()
            logger.warning(
                "webhook_signature_rejected",
                provider_key=provider_key,
                environment=self._environment,
            )
            raise ClassifiedIntegrationError(
                "Webhook HMAC-SHA256 signature verification failed",
                category=IntegrationErrorCategory.SIGNATURE_INVALID,
                provider_key=provider_key,
                status_code=401,
                retryable=False,
            )

        try:
            parsed = json.loads(raw_body.decode("utf-8"))
            if not isinstance(parsed, dict):
                parsed = {"payload": parsed}
        except Exception as exc:
            raise ClassifiedIntegrationError(
                f"Verified webhook payload is not valid JSON: {exc}",
                category=IntegrationErrorCategory.VALIDATION_ERROR,
                provider_key=provider_key,
                status_code=422,
                retryable=False,
            ) from exc

        external_event_id = str(parsed.get("event_id") or parsed.get("id") or uuid.uuid4())
        event_type = str(parsed.get("event_type") or parsed.get("type") or "callback")
        idem_key = validate_uuid4_idempotency_key(idempotency_key_header)

        existing = (
            await session.execute(
                select(IntegrationWebhookEvent).where(
                    IntegrationWebhookEvent.provider_key == provider_key,
                    IntegrationWebhookEvent.external_event_id == external_event_id,
                    IntegrationWebhookEvent.signature_valid.is_(True),
                )
            )
        ).scalar_one_or_none()
        if existing is not None:
            return WebhookReceiptResponse(
                event_record_id=existing.id,
                provider_key=provider_key,
                external_event_id=external_event_id,
                signature_valid=True,
                processing_status=existing.processing_status,
                duplicate_delivery=True,
                received_at=existing.received_at,
            )

        row = IntegrationWebhookEvent(
            provider_key=provider_key,
            external_event_id=external_event_id,
            idempotency_key=idem_key,
            signature_valid=True,
            processing_status="processed",
            event_type=event_type,
            payload_sanitized_json=_redact_payload(parsed),
            error_message=None,
            received_at=now,
        )
        session.add(row)
        await session.flush()

        logger.info(
            "webhook_verified_and_processed",
            provider_key=provider_key,
            external_event_id=external_event_id,
            event_type=event_type,
        )
        return WebhookReceiptResponse(
            event_record_id=row.id,
            provider_key=provider_key,
            external_event_id=external_event_id,
            signature_valid=True,
            processing_status="processed",
            duplicate_delivery=False,
            received_at=now,
        )
