"""Pre-ingestion PII redaction and strict metadata allowlisting for Langfuse telemetry."""

from __future__ import annotations

from typing import Any

from app.core.logging import redact_sensitive_value
from app.guardrails.pii_detector import (
    redact_structure_for_external_provider,
    scan_and_redact_sensitive_data,
)

# Strictly allowlisted trace metadata keys permitted to leave the application process.
# Telemetry identifiers MUST NEVER be treated as authorization proofs.
ALLOWLISTED_METADATA_KEYS: frozenset[str] = frozenset(
    {
        "trace_id",
        "user_id",
        "organization_id",
        "tenant_id",
        "workspace_id",
        "session_id",
        "workflow_id",
        "agent_name",
        "environment",
        "execution_status",
        "jurisdiction",
        "application_version",
        "gate_type",
        "gate_id",
        "phase",
        "step_count",
        "duration_ms",
        "retry_count",
        "error_code",
        "model",
        "provider",
        "artifact_count",
        "degraded_mode",
    }
)


def mask_telemetry_payload(data: Any) -> Any:
    """Scrub PII, banking secrets, raw docs, and credentials prior to Langfuse export."""
    if data is None:
        return None
    if isinstance(data, BaseException):
        return scan_and_redact_sensitive_data(str(data), mask_emails=True).redacted_text
    if isinstance(data, str):
        return scan_and_redact_sensitive_data(data, mask_emails=True).redacted_text
    if isinstance(data, dict):
        scrubbed: dict[str, Any] = {}
        for key, value in data.items():
            key_str = str(key)
            if any(
                blocked in key_str.lower()
                for blocked in (
                    "passport",
                    "emirates_id",
                    "iban",
                    "password",
                    "secret",
                    "raw_kyc",
                    "raw_document",
                    "financial_statement",
                    "authorization",
                )
            ):
                if isinstance(value, str):
                    scanned = scan_and_redact_sensitive_data(value, mask_emails=True)
                    scrubbed[key_str] = (
                        scanned.redacted_text if scanned.detected_categories else "[REDACTED_FIELD]"
                    )
                else:
                    scrubbed[key_str] = "[REDACTED_FIELD]"
            else:
                scrubbed[key_str] = mask_telemetry_payload(value)
        return scrubbed
    if isinstance(data, (list, tuple)):
        return [mask_telemetry_payload(item) for item in data]
    return redact_sensitive_value(redact_structure_for_external_provider(data))


def langfuse_mask_callback(*, data: Any, **kwargs: Any) -> Any:
    """Langfuse v5 `MaskFunction`-compliant adapter scrubbing payloads pre-ingest."""
    _ = kwargs
    return mask_telemetry_payload(data)


def build_allowlisted_metadata(raw_metadata: dict[str, Any] | None = None) -> dict[str, str]:
    """Filter metadata strictly against ALLOWLISTED_METADATA_KEYS and mask values cleanly."""
    if not raw_metadata:
        return {}
    clean: dict[str, str] = {}
    for key, val in raw_metadata.items():
        if key not in ALLOWLISTED_METADATA_KEYS or val is None:
            continue
        masked_val = mask_telemetry_payload(str(val))
        # Langfuse `propagate_attributes` requires string metadata <= 200 chars
        clean[key] = str(masked_val)[:200]
    return clean
