"""Structured logging setup with correlation context and PII redaction."""

from __future__ import annotations

import logging
import re
from typing import Any

import structlog

_EMIRATES_ID_RE = re.compile(r"\b784-?\d{4}-?\d{7}-?\d{1}\b")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
_PASSPORT_RE = re.compile(r"(?i)\b(passport(?:_number)?[:\s=]+)([A-PR-WY0-9]{6,9})\b")
_SECRET_RE = re.compile(r"\b(?:sk|pk)-(?:lf-)?[a-zA-Z0-9_\-]{16,}\b|Bearer\s+[a-zA-Z0-9_\-\.]{16,}")


def redact_sensitive_value(value: Any) -> Any:
    """Recursively scrub Emirates IDs, IBANs, labeled passports, and secrets."""
    if isinstance(value, str):
        masked = _EMIRATES_ID_RE.sub("[REDACTED_EMIRATES_ID]", value)
        masked = _IBAN_RE.sub("[REDACTED_IBAN]", masked)
        masked = _PASSPORT_RE.sub(r"\1[REDACTED_PASSPORT]", masked)
        masked = _SECRET_RE.sub("[REDACTED_SECRET]", masked)
        return masked
    if isinstance(value, dict):
        return {k: redact_sensitive_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_sensitive_value(item) for item in value]
    return value


def _pii_scrub_processor(
    _logger: Any, _method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Structlog processor ensuring zero unredacted PII is logged."""
    return {k: redact_sensitive_value(v) for k, v in event_dict.items()}


def configure_logging(*, log_level: str = "INFO", json_logs: bool = True) -> None:
    """Configure stdlib and structlog formatting for the application."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    logging.basicConfig(level=level, format="%(message)s")

    shared_processors: list[Any] = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        _pii_scrub_processor,
    ]

    renderer: Any = (
        structlog.processors.JSONRenderer() if json_logs else structlog.dev.ConsoleRenderer()
    )

    structlog.configure(
        processors=[*shared_processors, renderer],
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str) -> Any:
    """Return a bound structured logger instance."""
    return structlog.get_logger(name)
