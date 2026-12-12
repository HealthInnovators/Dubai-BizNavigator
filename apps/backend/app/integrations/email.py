"""Outbound transactional email port for verification, reset, and team invitations."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Literal, Protocol

from app.core.logging import get_logger

logger = get_logger("app.integrations.email")


@dataclass(frozen=True)
class DispatchedEmail:
    """Captured transactional auth email payload."""

    recipient: str
    kind: Literal[
        "email_verification",
        "password_reset",
        "organization_invitation",
        "compliance_reminder",
    ]
    subject: str
    token: str
    tenant_id: str
    dispatched_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class EmailDeliveryPort(Protocol):
    """Port interface for dispatching transactional authentication emails."""

    def send_auth_email(self, message: DispatchedEmail) -> None:
        """Deliver an authentication email (verification, reset, or invite)."""
        ...


class InMemoryLoggingEmailDelivery:
    """Non-production transactional email sink recording dispatches safely without PII leakage."""

    def __init__(self, *, capture_messages: bool = False) -> None:
        self._capture_messages = capture_messages
        self.sent_messages: list[DispatchedEmail] = []

    def send_auth_email(self, message: DispatchedEmail) -> None:
        """Log delivery metadata (never the secret token) and optionally buffer for tests."""
        if self._capture_messages:
            self.sent_messages.append(message)
        logger.info(
            "auth_email_dispatched",
            kind=message.kind,
            tenant_id=message.tenant_id,
            recipient_domain=message.recipient.split("@")[-1] if "@" in message.recipient else "",
        )

    def send_compliance_reminder(
        self,
        *,
        recipient: str,
        tenant_id: str,
        subject: str,
        deadline_reference: str,
    ) -> None:
        """Record safe compliance deadline email reminder without sensitive payload leakage."""
        msg = DispatchedEmail(
            recipient=recipient,
            kind="compliance_reminder",
            subject=subject,
            token=deadline_reference,
            tenant_id=tenant_id,
        )
        if self._capture_messages:
            self.sent_messages.append(msg)
        logger.info(
            "compliance_reminder_email_dispatched",
            tenant_id=tenant_id,
            subject=subject,
            deadline_reference=deadline_reference,
        )
