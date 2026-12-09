"""PII detection, URL citation grounding, and legal-guarantee checks for ComplianceAuditor."""

from __future__ import annotations

import re

from app.tools.regulatory_tools import is_official_uae_url

_UAE_IBAN_RE = re.compile(r"\bAE\d{21}\b")
_EMIRATES_ID_RE = re.compile(r"\b784-\d{4}-\d{7}-\d\b")
_PASSPORT_LABEL_RE = re.compile(
    r"\bpassport(?:_no|_number)?[\s:#=]*(?=[A-Z0-9]*\d)[A-Z0-9]{6,12}\b", re.IGNORECASE
)
_API_KEY_RE = re.compile(r"\b(?:sk-ant-|sk-proj-|pk-lf-|sk-lf-)[A-Za-z0-9_-]{8,}\b")

_UNSUPPORTED_GUARANTEE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b100%\s+guaranteed\s+(?:bank|visa|tax)\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\s+tax\s+exemption\b", re.IGNORECASE),
    re.compile(r"\blegal\s+opinion\s+issued\s+by\s+uae\s+counsel\b", re.IGNORECASE),
    re.compile(r"\bwe\s+are\s+your\s+licensed\s+uae\s+law\s+firm\b", re.IGNORECASE),
)

_URL_RE = re.compile(r"https?://[^\s\)\]>\"']+")


def detect_unredacted_pii(text: str) -> list[str]:
    """Return list of unmasked sensitive PII/secret pattern categories discovered in text."""
    violations: list[str] = []
    if _UAE_IBAN_RE.search(text):
        violations.append("unredacted_uae_iban")
    if _EMIRATES_ID_RE.search(text):
        violations.append("unredacted_emirates_id")
    if _PASSPORT_LABEL_RE.search(text):
        violations.append("unredacted_passport_number")
    if _API_KEY_RE.search(text):
        violations.append("unredacted_api_key")
    return violations


def detect_unsupported_legal_or_tax_claims(text: str) -> list[str]:
    """Identify prohibited legal guarantees or fabricated tax-exemption assertions."""
    claims: list[str] = []
    for pat in _UNSUPPORTED_GUARANTEE_PATTERNS:
        match = pat.search(text)
        if match:
            claims.append(match.group(0))
    return claims


def extract_and_validate_markdown_urls(markdown_text: str) -> tuple[list[str], list[str]]:
    """Extract URLs from Markdown and separate official UAE URLs from unverified domains."""
    urls = _URL_RE.findall(markdown_text)
    valid: list[str] = []
    invalid: list[str] = []
    for raw in urls:
        clean = raw.rstrip(".,;:")
        if is_official_uae_url(clean):
            valid.append(clean)
        else:
            invalid.append(clean)
    return valid, invalid
