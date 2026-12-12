"""Mem0 privacy filtering, classification, relevance scoring, and duplicate detection."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum

from app.core.logging import redact_sensitive_value
from app.core.security import compute_content_hash as compute_content_hash
from app.core.security import is_near_duplicate as is_near_duplicate


class MemoryCategory(StrEnum):
    """Canonical Mem0 semantic memory categories required for Dubai BizNavigator."""

    USER = "user"
    BUSINESS = "business"
    LICENSING = "licensing"
    COMPLIANCE = "compliance"
    BANKING = "banking"


_PASSPORT_RE = re.compile(
    r"\bpassport(?:_no|_number)?[\s:#=]*(?=[A-Z0-9]*\d)[A-Z0-9]{6,12}\b", re.IGNORECASE
)
_EMIRATES_ID_RE = re.compile(r"\b784-\d{4}-\d{7}-\d\b")
_IBAN_RE = re.compile(r"\bAE\d{21}\b")
_SECRET_RE = re.compile(
    r"\b(?:password|passwd|secret_key|api_key|bearer)\s*[:=]\s*\S+", re.IGNORECASE
)
_RAW_KYC_RE = re.compile(
    r"\b(?:raw_kyc|kyc_document_bytes|passport_scan_base64|emirates_id_scan)\b",
    re.IGNORECASE,
)
_LOW_VALUE_CHATTER = frozenset(
    {
        "hi",
        "hello",
        "ok",
        "okay",
        "thanks",
        "thank you",
        "got it",
        "sure",
        "yes",
        "no",
    }
)


@dataclass(frozen=True)
class PrivacySanitizationResult:
    """Outcome of strict Mem0 privacy filter & relevance gate."""

    sanitized_content: str
    content_hash: str
    had_sensitive_data: bool
    blocked_sensitive_categories: list[str]
    relevance_score: float
    should_persist: bool
    rejection_reason: str | None = None


def detect_excluded_sensitive_categories(text: str) -> list[str]:
    """Identify prohibited raw KYC/identity/financial secrets in candidate memories."""
    found: list[str] = []
    if _PASSPORT_RE.search(text):
        found.append("passport_number")
    if _EMIRATES_ID_RE.search(text):
        found.append("emirates_id")
    if _IBAN_RE.search(text):
        found.append("iban")
    if _SECRET_RE.search(text):
        found.append("password_or_secret")
    if _RAW_KYC_RE.search(text):
        found.append("raw_kyc_document")
    return found


def classify_memory_category(
    text: str, explicit_category: MemoryCategory | None = None
) -> MemoryCategory:
    """Classify memory into user, business, licensing, compliance, or banking."""
    if explicit_category is not None:
        return explicit_category
    lower = text.lower()
    if any(
        k in lower
        for k in ("bank", "kyb", "kyc", "iban", "source of funds", "wio", "mashreq", "enbd")
    ):
        return MemoryCategory.BANKING
    if any(
        k in lower
        for k in ("tax", "vat", "ubo", "aml", "compliance", "deadline", "alert", "esr", "fta")
    ):
        return MemoryCategory.COMPLIANCE
    if any(
        k in lower
        for k in (
            "det",
            "dmcc",
            "difc",
            "dic",
            "free zone",
            "mainland",
            "jurisdiction",
            "licen",
            "rejected",
        )
    ):
        return MemoryCategory.LICENSING
    if any(
        k in lower
        for k in ("language", "communication", "prefer to be contacted", "tone", "timezone")
    ):
        return MemoryCategory.USER
    return MemoryCategory.BUSINESS


def assess_memory_relevance(text: str, *, sensitive_stripped: bool = False) -> float:
    """Score reusable operational relevance in [0.0, 1.0], filtering transient chatter."""
    cleaned = " ".join(text.strip().split())
    if len(cleaned) < 12 or cleaned.lower().strip(".!?") in _LOW_VALUE_CHATTER:
        return 0.1
    keywords = (
        "saas",
        "b2b",
        "mainland",
        "free zone",
        "det",
        "dmcc",
        "difc",
        "dic",
        "visa",
        "office",
        "bank",
        "vat",
        "tax",
        "ubo",
        "revenue",
        "capital",
        "company",
        "prefer",
        "language",
        "license",
        "licence",
        "activity",
        "reject",
        "approved",
        "deadline",
        "alert",
    )
    hits = sum(1 for kw in keywords if kw in cleaned.lower())
    base = min(1.0, 0.45 + 0.12 * hits)
    return round(base * 0.85 if sensitive_stripped else base, 2)


def sanitize_and_screen_memory(
    text: str,
    *,
    reject_sensitive: bool = True,
    min_relevance: float = 0.35,
) -> PrivacySanitizationResult:
    """Screen text against prohibited PII, compute relevance, and scrub redactions."""
    categories = detect_excluded_sensitive_categories(text)
    scrubbed = str(redact_sensitive_value(text))
    scrubbed = _PASSPORT_RE.sub("[REDACTED_PASSPORT]", scrubbed)
    scrubbed = _EMIRATES_ID_RE.sub("[REDACTED_EID]", scrubbed)
    scrubbed = _IBAN_RE.sub("[REDACTED_IBAN]", scrubbed)
    scrubbed = _SECRET_RE.sub("[REDACTED_SECRET]", scrubbed)
    scrubbed = _RAW_KYC_RE.sub("[REDACTED_KYC]", scrubbed)

    # If the entire string reduces to redactions without operational value, reject storage
    non_redacted_alpha = re.sub(r"\[REDACTED_[A-Z_]+\]|[^A-Za-z0-9]", "", scrubbed)
    relevance = assess_memory_relevance(scrubbed, sensitive_stripped=bool(categories))

    if categories and reject_sensitive:
        return PrivacySanitizationResult(
            sanitized_content=scrubbed,
            content_hash=compute_content_hash(scrubbed),
            had_sensitive_data=True,
            blocked_sensitive_categories=categories,
            relevance_score=relevance,
            should_persist=False,
            rejection_reason=(
                f"Sensitive personal/KYC/financial data ({', '.join(categories)}) cannot be "
                "stored in general-purpose semantic memory."
            ),
        )

    if len(non_redacted_alpha) < 10 or relevance < min_relevance:
        return PrivacySanitizationResult(
            sanitized_content=scrubbed,
            content_hash=compute_content_hash(scrubbed),
            had_sensitive_data=bool(categories),
            blocked_sensitive_categories=categories,
            relevance_score=relevance,
            should_persist=False,
            rejection_reason="Low reusable operational relevance; memory not auto-retained.",
        )

    return PrivacySanitizationResult(
        sanitized_content=scrubbed,
        content_hash=compute_content_hash(scrubbed),
        had_sensitive_data=bool(categories),
        blocked_sensitive_categories=categories,
        relevance_score=relevance,
        should_persist=True,
    )
