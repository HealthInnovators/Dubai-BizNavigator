"""Unit tests for Langfuse observability client and PII redaction."""

from __future__ import annotations

from unittest.mock import MagicMock

from app.core.config import Environment, Settings
from app.observability.langfuse_client import LangfuseObservabilityService


def test_pii_redaction_scrubs_uae_identifiers() -> None:
    """Emirates IDs, IBANs, labeled passports, and API secrets must be scrubbed."""
    payload = {
        "emirates_id": "784-1990-1234567-1",
        "iban": "AE070331234567890123456",
        "notes": "passport_number: N12345678 verified",
        "token": "Bearer sk-lf-1234567890abcdef12345",
    }
    clean = LangfuseObservabilityService.mask_pii(payload)
    assert clean["emirates_id"] == "[REDACTED_EMIRATES_ID]"
    assert clean["iban"] == "[REDACTED_IBAN]"
    assert "[REDACTED_PASSPORT]" in clean["notes"]
    assert "N12345678" not in clean["notes"]
    assert "[REDACTED_SECRET]" in clean["token"]


async def test_langfuse_auth_check_and_flush() -> None:
    """Verify Langfuse client checks authentication and flushes on exit."""
    mock_client = MagicMock()
    mock_client.auth_check.return_value = True
    cfg = Settings(ENVIRONMENT=Environment.TESTING, LANGFUSE_ENABLED=True)
    svc = LangfuseObservabilityService(settings=cfg, client=mock_client)

    assert svc.auth_check() is True
    await svc.flush()
    mock_client.flush.assert_called_once()
