"""Replaceable AI safety, NVIDIA NeMo Guardrails, PII detection, and HITL enforcement."""

from app.guardrails.nemo_adapter import (
    ADVISORY_DISCLAIMER,
    NemoGuardrailsAdapter,
    enforce_non_bypassable_hitl_gate,
    resolve_guardrails_config_dir,
)
from app.guardrails.pii_detector import (
    SensitiveDataScanResult,
    redact_structure_for_external_provider,
    scan_and_redact_sensitive_data,
)
from app.guardrails.port import (
    EvidenceCategory,
    GuardrailAction,
    GuardrailsPort,
    GuardrailVerdict,
)

__all__ = [
    "ADVISORY_DISCLAIMER",
    "EvidenceCategory",
    "GuardrailAction",
    "GuardrailVerdict",
    "GuardrailsPort",
    "NemoGuardrailsAdapter",
    "SensitiveDataScanResult",
    "enforce_non_bypassable_hitl_gate",
    "redact_structure_for_external_provider",
    "resolve_guardrails_config_dir",
    "scan_and_redact_sensitive_data",
]
