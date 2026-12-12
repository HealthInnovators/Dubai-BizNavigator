"""Deterministic + contextual sensitive data detection and redaction prior to external calls."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.core.logging import redact_sensitive_value

_EMIRATES_ID_RE = re.compile(r"\b784-?\d{4}-?\d{7}-?\d\b")
_IBAN_RE = re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b")
_PASSPORT_RE = re.compile(
    r"\bpassport(?:_no|_number)?[\s:#=]*(?=[A-Z0-9]*\d)[A-Z0-9]{6,12}\b", re.IGNORECASE
)
_PHONE_RE = re.compile(r"(?:\+971|00971|\+\d{1,3})[\s-]?(?:\d[\s-]?){7,11}\b|\b05\d[\s-]?\d{7}\b")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_BANK_ACCT_RE = re.compile(
    r"\b(?:bank_account|account_no|account_number|iban_ref|swift_account)\s*[:=#]?\s*\d{6,20}\b",
    re.IGNORECASE,
)
_PERSONAL_ID_RE = re.compile(
    r"\b(?:national_id|dob|date_of_birth|visa_uid|unified_number)\s*[:=#]\s*[^\s,;]+",
    re.IGNORECASE,
)
_API_SECRET_RE = re.compile(
    r"\b(?:sk-ant-|sk-proj-|pk-lf-|sk-lf-|password\s*[:=]|secret\s*[:=])\S+",
    re.IGNORECASE,
)

# Contextual pattern for confidential financial disclosures without flagging generic regulatory wording
_CONFIDENTIAL_FINANCIAL_RE = re.compile(
    r"\b(?:confidential\s+(?:balance\s+sheet|financials|p&l)|"
    r"private\s+cap\s+table\s+valuation|"
    r"shareholder\s+net\s+worth\s+declaration|"
    r"undisclosed\s+source\s+of\s+wealth|"
    r"bank\s+statement\s+balance\s*[:=]|"
    r"audited\s+financial\s+statement\s+(?:shows?|assets?|revenue|balance))\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class SensitiveDataScanResult:
    """Result of scanning and redacting text for PII and confidential corporate financials."""

    redacted_text: str
    detected_categories: list[str]
    has_sensitive_data: bool
    has_confidential_financials: bool


def scan_and_redact_sensitive_data(
    text: str,
    *,
    mask_emails: bool = False,
) -> SensitiveDataScanResult:
    """Detect & mask PII, bank identifiers, and confidential financials prior to external API calls."""
    detected: list[str] = []

    if _EMIRATES_ID_RE.search(text):
        detected.append("emirates_id")
    if _PASSPORT_RE.search(text):
        detected.append("passport_number")
    if _IBAN_RE.search(text):
        detected.append("iban")
    if _BANK_ACCT_RE.search(text):
        detected.append("bank_account")
    if _PHONE_RE.search(text):
        detected.append("phone_number")
    if _PERSONAL_ID_RE.search(text):
        detected.append("personal_identity_metadata")
    if _API_SECRET_RE.search(text):
        detected.append("credential_or_api_key")
    if mask_emails and _EMAIL_RE.search(text):
        detected.append("email_address")

    scrubbed = str(redact_sensitive_value(text))
    scrubbed = _EMIRATES_ID_RE.sub("[REDACTED_EMIRATES_ID]", scrubbed)
    scrubbed = _PASSPORT_RE.sub("[REDACTED_PASSPORT]", scrubbed)
    scrubbed = _IBAN_RE.sub("[REDACTED_IBAN]", scrubbed)
    scrubbed = _BANK_ACCT_RE.sub("[REDACTED_BANK_ACCOUNT]", scrubbed)
    scrubbed = _PHONE_RE.sub("[REDACTED_PHONE]", scrubbed)
    scrubbed = _PERSONAL_ID_RE.sub("[REDACTED_PERSONAL_ID]", scrubbed)
    scrubbed = _API_SECRET_RE.sub("[REDACTED_SECRET]", scrubbed)
    if mask_emails:
        scrubbed = _EMAIL_RE.sub("[REDACTED_EMAIL]", scrubbed)

    has_conf_fin = bool(_CONFIDENTIAL_FINANCIAL_RE.search(scrubbed))
    if has_conf_fin:
        detected.append("confidential_financial_context")

    return SensitiveDataScanResult(
        redacted_text=scrubbed,
        detected_categories=list(dict.fromkeys(detected)),
        has_sensitive_data=len(detected) > 0,
        has_confidential_financials=has_conf_fin,
    )


def redact_structure_for_external_provider(payload: Any) -> Any:
    """Deeply mask sensitive fields before dispatching any payload to an external provider."""
    if isinstance(payload, str):
        return scan_and_redact_sensitive_data(payload, mask_emails=True).redacted_text
    if isinstance(payload, dict):
        return {k: redact_structure_for_external_provider(v) for k, v in payload.items()}
    if isinstance(payload, list):
        return [redact_structure_for_external_provider(v) for v in payload]
    return payload
