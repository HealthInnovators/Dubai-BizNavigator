"""Offline SMTP boundary tests; no connection to a mail server."""

import ssl
import threading
import traceback
from unittest.mock import MagicMock

import pytest

from app.core.config import Environment, Settings
from app.core.exceptions import ExternalServiceError, ValidationError
from app.integrations.email import (
    DispatchedEmail,
    InMemoryLoggingEmailDelivery,
    SMTPEmailDelivery,
    UnavailableEmailDelivery,
    build_email_delivery,
    dispatch_auth_email,
)


def settings(**values):
    return Settings(
        _env_file=None,
        ENVIRONMENT="testing",
        EMAIL_PROVIDER="smtp",
        SMTP_HOST="smtp.example.invalid",
        EMAIL_FROM_ADDRESS="sender@example.invalid",
        EMAIL_APP_BASE_URL="https://app.example.invalid",
        **values,
    )


def message(**values):
    args = {
        "recipient": "synthetic@example.invalid",
        "kind": "password_reset",
        "subject": "Reset password",
        "token": "SYNTHETIC_RESET_MARKER",
        "tenant_id": "synthetic-tenant",
    }
    args.update(values)
    return DispatchedEmail(**args)


@pytest.mark.parametrize("env", list(Environment))
def test_logging_sink_only_in_development_and_testing(env):
    cfg = Settings(_env_file=None, ENVIRONMENT="testing").model_copy(update={"ENVIRONMENT": env})
    adapter = build_email_delivery(cfg)
    if env in {Environment.TESTING, Environment.DEVELOPMENT}:
        assert isinstance(adapter, InMemoryLoggingEmailDelivery)
    else:
        assert isinstance(adapter, UnavailableEmailDelivery)
        with pytest.raises(ExternalServiceError):
            adapter.send_auth_email(message())


@pytest.mark.parametrize("security", ["implicit_tls", "starttls"])
def test_smtp_acceptance_requires_verified_tls_and_timeout(monkeypatch, security):
    client = MagicMock()
    client.__enter__.return_value = client
    client.send_message.return_value = {}
    factory = MagicMock(return_value=client)
    monkeypatch.setattr(
        "smtplib.SMTP_SSL" if security == "implicit_tls" else "smtplib.SMTP", factory
    )
    SMTPEmailDelivery(settings(SMTP_SECURITY=security)).send_auth_email(message())
    assert factory.call_args.kwargs["timeout"] == 5
    context = (
        factory.call_args.kwargs["context"]
        if security == "implicit_tls"
        else client.starttls.call_args.kwargs["context"]
    )
    assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
    assert context.minimum_version == ssl.TLSVersion.TLSv1_3
    assert client.send_message.call_count == 1


@pytest.mark.parametrize(
    "failure", [TimeoutError("SYNTHETIC_SECRET"), RuntimeError("Authorization: SYNTHETIC_PRIVATE")]
)
def test_provider_error_chain_is_suppressed(monkeypatch, failure):
    monkeypatch.setattr("smtplib.SMTP_SSL", MagicMock(side_effect=failure))
    with pytest.raises(ExternalServiceError) as caught:
        SMTPEmailDelivery(settings()).send_auth_email(message())
    formatted = "".join(traceback.format_exception(caught.value))
    assert "SYNTHETIC_SECRET" not in formatted and "SYNTHETIC_PRIVATE" not in formatted
    assert caught.value.__suppress_context__


def test_rejected_recipient_is_not_reported_as_accepted(monkeypatch):
    client = MagicMock()
    client.__enter__.return_value = client
    client.send_message.return_value = {
        "synthetic@example.invalid": (550, b"SYNTHETIC_PRIVATE_BODY")
    }
    monkeypatch.setattr("smtplib.SMTP_SSL", lambda *a, **k: client)
    with pytest.raises(ExternalServiceError):
        SMTPEmailDelivery(settings()).send_auth_email(message())


@pytest.mark.parametrize(
    "recipient",
    ["invalid", "bad\r\nBcc: hidden@example.invalid", "Name <synthetic@example.invalid>"],
)
def test_recipient_injection_is_rejected_without_network(recipient):
    with pytest.raises(ValidationError):
        SMTPEmailDelivery(settings()).render(message(recipient=recipient))


def test_subject_injection_is_rejected():
    with pytest.raises(ValidationError):
        SMTPEmailDelivery(settings()).render(message(subject="Reset\nBcc: synthetic"))


@pytest.mark.parametrize(
    "url",
    [
        "http://app.example.invalid",
        "https://user:synthetic@app.example.invalid",
        "https://app.example.invalid/?redirect=external",
        "https://app.example.invalid/#frag",
    ],
)
def test_deployment_base_url_is_trusted_https_without_credentials(url):
    cfg = settings().model_copy(
        update={"ENVIRONMENT": Environment.PRODUCTION, "EMAIL_APP_BASE_URL": url}
    )
    with pytest.raises(ValidationError):
        SMTPEmailDelivery(cfg)


@pytest.mark.parametrize(
    "kind,route",
    [
        ("password_reset", "/reset-password?token="),
        ("email_verification", "/verify-email?token="),
        ("organization_invitation", "/onboarding?invite="),
    ],
)
def test_links_match_frontend_routes_and_encode_tokens(kind, route):
    mail = SMTPEmailDelivery(settings()).render(message(kind=kind, token="SYNTHETIC<& token"))
    plain = mail.get_body(preferencelist=("plain",)).get_content()
    assert "https://app.example.invalid" + route in plain
    assert "SYNTHETIC%3C%26+token" in plain
    assert "<script>" not in mail.get_body(preferencelist=("html",)).get_content()


async def test_async_dispatch_offloads_and_has_no_false_success():
    parent = threading.get_ident()
    called = []
    adapter = MagicMock()
    adapter.send_auth_email.side_effect = lambda msg: called.append(threading.get_ident())
    assert await dispatch_auth_email(adapter, message()) is True
    assert called and called[0] != parent
    assert await dispatch_auth_email(UnavailableEmailDelivery(), message()) is False


def test_dev_sink_logs_no_token_or_recipient(capsys):
    from app.core.logging import configure_logging

    configure_logging(log_level="INFO", json_logs=True)
    sink = InMemoryLoggingEmailDelivery(capture_messages=True)
    sink.send_auth_email(message())
    captured = capsys.readouterr()
    assert "SYNTHETIC_RESET_MARKER" not in captured.out + captured.err
    assert "synthetic@example.invalid" not in captured.out + captured.err
    assert len(sink.sent_messages) == 1
    assert "SYNTHETIC_RESET_MARKER" not in repr(message())


def test_smtp_concurrency_is_fail_closed_without_queueing_connections():
    adapter = SMTPEmailDelivery(settings())
    for _ in range(4):
        assert adapter._slots.acquire(blocking=False)
    with pytest.raises(ExternalServiceError, match="capacity"):
        adapter.send_auth_email(message())
    for _ in range(4):
        adapter._slots.release()


def test_smtp_initialization_rejects_partial_credentials():
    with pytest.raises(ValidationError):
        SMTPEmailDelivery(settings(SMTP_USERNAME="synthetic-user"))


def test_invalid_smtp_configuration_fails_before_subsystem_allocation(monkeypatch):
    from app.api import deps

    allocation = MagicMock(side_effect=AssertionError("SYNTHETIC_ALLOCATION_BEFORE_VALIDATION"))
    monkeypatch.setattr(deps, "DatabaseManager", allocation)
    with pytest.raises(ValidationError):
        deps.build_container(settings().model_copy(update={"SMTP_HOST": ""}))
    allocation.assert_not_called()
