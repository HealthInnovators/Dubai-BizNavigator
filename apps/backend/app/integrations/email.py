"""Transactional email port; SMTP acceptance is not confirmed delivery."""

from __future__ import annotations

import asyncio
import html
import smtplib
import ssl
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.message import EmailMessage
from typing import Literal, Protocol
from urllib.parse import urlencode, urlsplit

from app.core.config import Environment, Settings
from app.core.email_validation import validate_header, validate_mailbox
from app.core.exceptions import ExternalServiceError, ValidationError
from app.core.logging import get_logger

logger = get_logger("app.integrations.email")


@dataclass(frozen=True)
class DispatchedEmail:
    recipient: str = field(repr=False)
    kind: Literal[
        "email_verification", "password_reset", "organization_invitation", "compliance_reminder"
    ]
    subject: str
    token: str = field(repr=False)
    tenant_id: str
    dispatched_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class EmailDeliveryPort(Protocol):
    def send_auth_email(self, message: DispatchedEmail) -> None: ...
    def send_compliance_reminder(
        self, *, recipient: str, tenant_id: str, subject: str, deadline_reference: str
    ) -> None: ...


class ReminderDelivery:
    def send_auth_email(self, message: DispatchedEmail) -> None:
        raise NotImplementedError

    def send_compliance_reminder(
        self, *, recipient: str, tenant_id: str, subject: str, deadline_reference: str
    ) -> None:
        self.send_auth_email(
            DispatchedEmail(
                recipient=recipient,
                kind="compliance_reminder",
                subject=subject,
                token=deadline_reference,
                tenant_id=tenant_id,
            )
        )


class InMemoryLoggingEmailDelivery(ReminderDelivery):
    """Explicit development/testing sink. Never logs tokens, recipients or payloads."""

    def __init__(self, *, capture_messages: bool = False) -> None:
        self._capture_messages = capture_messages
        self.sent_messages: list[DispatchedEmail] = []

    def send_auth_email(self, message: DispatchedEmail) -> None:
        validate_mailbox(message.recipient)
        validate_header(message.subject)
        if self._capture_messages:
            self.sent_messages.append(message)
        logger.info("auth_email_development_sink", kind=message.kind)


class UnavailableEmailDelivery(ReminderDelivery):
    def send_auth_email(self, message: DispatchedEmail) -> None:
        raise ExternalServiceError("Transactional email is not configured.", status_code=503)


class SMTPEmailDelivery(ReminderDelivery):
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._slots = threading.BoundedSemaphore(4)
        validate_mailbox(settings.EMAIL_FROM_ADDRESS)
        validate_header(settings.SMTP_HOST)
        parsed = urlsplit(settings.EMAIL_APP_BASE_URL)
        deployment = settings.ENVIRONMENT in {Environment.STAGING, Environment.PRODUCTION}
        if (
            not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.scheme not in ({"https"} if deployment else {"http", "https"})
            or any(c.isspace() for c in settings.EMAIL_APP_BASE_URL)
        ):
            raise ValidationError("Invalid trusted application email URL.")
        if bool(settings.SMTP_USERNAME) != bool(settings.SMTP_PASSWORD.get_secret_value()):
            raise ValidationError("SMTP authentication configuration is incomplete.")

    def render(self, message: DispatchedEmail) -> EmailMessage:
        validate_mailbox(message.recipient)
        validate_header(message.subject)
        base = self.settings.EMAIL_APP_BASE_URL.rstrip("/")
        routes = {
            "email_verification": ("/verify-email", "token"),
            "password_reset": ("/reset-password", "token"),
            "organization_invitation": ("/onboarding", "invite"),
        }
        if message.kind in routes:
            route, key = routes[message.kind]
            expiry = (
                f"{self.settings.EMAIL_VERIFICATION_EXPIRE_HOURS} hours"
                if message.kind == "email_verification"
                else f"{self.settings.PASSWORD_RESET_EXPIRE_MINUTES} minutes"
                if message.kind == "password_reset"
                else f"{self.settings.INVITATION_EXPIRE_DAYS} days"
            )
            body = f"Use this single-use link within {expiry}: {base}{route}?{urlencode({key: message.token})}"
        else:
            body = "Compliance reminder reference: " + message.token
        mail = EmailMessage()
        mail["From"] = self.settings.EMAIL_FROM_ADDRESS
        mail["To"] = message.recipient
        mail["Subject"] = message.subject
        mail.set_content(body)
        mail.add_alternative("<p>" + html.escape(body) + "</p>", subtype="html")
        return mail

    def send_auth_email(self, message: DispatchedEmail) -> None:
        if not self._slots.acquire(blocking=False):
            raise ExternalServiceError("Email acceptance capacity is unavailable.", status_code=503)
        try:
            self._send_once(message)
        finally:
            self._slots.release()

    def _send_once(self, message: DispatchedEmail) -> None:
        mail = self.render(message)
        context = ssl.create_default_context()
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        client: smtplib.SMTP
        try:
            if self.settings.SMTP_SECURITY == "implicit_tls":
                client = smtplib.SMTP_SSL(
                    self.settings.SMTP_HOST,
                    self.settings.SMTP_PORT,
                    timeout=self.settings.EMAIL_TIMEOUT_SECONDS,
                    context=context,
                )
            else:
                client = smtplib.SMTP(
                    self.settings.SMTP_HOST,
                    self.settings.SMTP_PORT,
                    timeout=self.settings.EMAIL_TIMEOUT_SECONDS,
                )
            with client:
                if self.settings.SMTP_SECURITY == "starttls":
                    client.starttls(context=context)
                if self.settings.SMTP_USERNAME:
                    client.login(
                        self.settings.SMTP_USERNAME, self.settings.SMTP_PASSWORD.get_secret_value()
                    )
                refused = client.send_message(mail)
                if refused:
                    raise RuntimeError("Recipient rejected")
        except Exception:
            raise ExternalServiceError(
                "Email provider acceptance failed or is uncertain.", status_code=503
            ) from None
        logger.info("auth_email_provider_accepted", kind=message.kind, provider="smtp")


def build_email_delivery(settings: Settings) -> EmailDeliveryPort:
    if settings.EMAIL_PROVIDER == "smtp":
        return SMTPEmailDelivery(settings)
    if settings.EMAIL_PROVIDER == "in_memory" and settings.ENVIRONMENT in {
        Environment.DEVELOPMENT,
        Environment.TESTING,
    }:
        return InMemoryLoggingEmailDelivery(capture_messages=settings.is_testing)
    return UnavailableEmailDelivery()


async def dispatch_auth_email(delivery: EmailDeliveryPort, message: DispatchedEmail) -> bool:
    """No retries: committed account/token survives failure; public response stays generic."""
    try:
        await asyncio.to_thread(delivery.send_auth_email, message)
    except ExternalServiceError:
        logger.warning("auth_email_acceptance_unavailable", kind=message.kind)
        return False
    return True
