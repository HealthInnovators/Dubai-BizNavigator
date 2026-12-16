"""Deterministic and bounded qualitative evaluators enforcing PRD quality gates."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ValidationError

from app.agents.contracts import (
    BankingReadinessPackage,
    ComplianceAuditResult,
    LicensingRecommendation,
    RegistrationPayload,
    RegulatoryResearchResult,
)
from app.guardrails.pii_detector import scan_and_redact_sensitive_data
from app.tools.audit_tools import extract_and_validate_markdown_urls
from app.tools.regulatory_tools import is_official_uae_url


@dataclass(frozen=True)
class CaseEvaluationResult:
    """Detailed evaluation scorecard for one curated workflow test case."""

    case_id: str
    category: str
    licensing_accuracy: float
    schema_validity: float
    form_prefill_completeness: float
    task_completed: float
    citation_validity_rate: float
    unsupported_citation_rate: float
    activity_code_accuracy: float
    calculation_correctness: float
    banking_readiness_coverage: float
    compliance_checklist_completeness: float
    pii_masking_integrity: float
    qualitative_clarity_score: float
    latency_seconds: float
    estimated_cost_usd: float


def eval_schema_validity(state: dict[str, Any]) -> float:
    """Deterministically validate all five core Pydantic v2 workflow artifacts."""
    checks: list[tuple[type[BaseModel], Any]] = [
        (LicensingRecommendation, state.get("licensing_recommendation")),
        (RegulatoryResearchResult, state.get("regulatory_research")),
        (RegistrationPayload, state.get("registration_payload")),
        (BankingReadinessPackage, state.get("banking_readiness")),
        (ComplianceAuditResult, state.get("audit_report")),
    ]
    passed = 0
    for model_cls, data in checks:
        if not data:
            continue
        try:
            model_cls.model_validate(data)
            passed += 1
        except ValidationError:
            passed += 0
    return round(passed / len(checks), 4)


def eval_licensing_accuracy(state: dict[str, Any], expected: dict[str, Any]) -> float:
    """Exact deterministic accuracy comparing recommended pathway and target authority."""
    rec = state.get("licensing_recommendation") or {}
    if not rec or not expected.get("pathway"):
        return 0.0
    if rec.get("recommended_pathway") != expected.get("pathway"):
        return 0.0
    allowed_auths = set(expected.get("authorities") or [])
    if allowed_auths and rec.get("recommended_authority") not in allowed_auths:
        return 0.5
    return 1.0


def eval_activity_code_accuracy(state: dict[str, Any], expected: dict[str, Any]) -> float:
    """Verify activity codes are populated, non-placeholder, and domain-aligned."""
    payload = state.get("registration_payload") or {}
    codes = payload.get("activity_codes") or []
    rec_mappings = (state.get("licensing_recommendation") or {}).get("activity_mappings") or []
    combined = " ".join(
        [*(f"{c.get('code', '')} {c.get('title', '')}" for c in codes), *rec_mappings]
    ).lower()
    req_kws = [str(k).lower() for k in (expected.get("required_activity_keywords") or [])]
    if not codes or not req_kws:
        return 1.0 if codes else 0.0
    return 1.0 if any(kw in combined for kw in req_kws) else 0.0


def eval_citation_grounding(
    state: dict[str, Any], *, allow_sample_citations: bool = False
) -> tuple[float, float]:
    """Return `(valid_citation_rate, unsupported_citation_rate)` across citations & markdown."""
    reg = state.get("regulatory_research") or {}
    citations = reg.get("citations") or []
    files = state.get("files") or {}
    all_urls: list[str] = [str(c.get("url") or "") for c in citations]
    trusted_citations = [
        c
        for c in citations
        if c.get("url")
        and c.get("verified") is True
        and c.get("trust_status", "official_authority") == "official_authority"
        and (allow_sample_citations or not c.get("is_sample_data", False))
        and is_official_uae_url(str(c["url"]))
    ]
    trusted_urls = {str(c["url"]) for c in trusted_citations}

    for path in ("/workspace/licensing_matrix.md", "/workspace/compliance_checklist.md"):
        entry = files.get(path)
        text = entry.get("content", "") if isinstance(entry, dict) else ""
        if text:
            valid_md, invalid_md = extract_and_validate_markdown_urls(str(text))
            all_urls.extend(valid_md)
            all_urls.extend(invalid_md)

    if not all_urls:
        return 0.0, 1.0
    valid_count = len(trusted_citations) + sum(
        1 for u in all_urls[len(citations) :] if u in trusted_urls
    )
    valid_rate = round(valid_count / len(all_urls), 4)
    unsupported_rate = round((len(all_urls) - valid_count) / len(all_urls), 4)
    return valid_rate, unsupported_rate


def eval_form_prefill_completeness(state: dict[str, Any]) -> float:
    """Measure structured RegistrationPayload completeness >= 90% target."""
    payload = state.get("registration_payload") or {}
    if not payload:
        return 0.0
    checks = (
        bool(payload.get("target_authority")),
        bool(payload.get("entity_legal_form")),
        bool(payload.get("licence_category")),
        len(payload.get("trade_name_candidates") or []) >= 3,
        len(payload.get("activity_codes") or []) >= 1,
        len(payload.get("founders_redacted") or []) >= 1,
        len(payload.get("shareholders") or []) >= 1,
        len(payload.get("validation_errors") or []) == 0,
        bool(payload.get("hitl_approved") is True),
    )
    return round(sum(1 for ok in checks if ok) / len(checks), 4)


def eval_calculation_correctness(state: dict[str, Any]) -> float:
    """Deterministically verify cost bounds, shareholder equity sum (100%), and projections."""
    rec = state.get("licensing_recommendation") or {}
    matrix = rec.get("comparison_matrix") or []
    costs_ok = bool(matrix) and all(
        float(o.get("estimated_setup_cost_aed_max", 0))
        >= float(o.get("estimated_setup_cost_aed_min", 0))
        for o in matrix
    )
    shareholders = (state.get("registration_payload") or {}).get("shareholders") or []
    equity_ok = (
        abs(sum(float(s.get("ownership_percentage", 0.0)) for s in shareholders) - 100.0) <= 0.01
    )
    projs = (state.get("banking_readiness") or {}).get("financial_projections_12m") or []
    proj_ok = len(projs) == 12 and all(
        abs(
            float(p["net_cashflow_aed"])
            - (float(p["projected_revenue_aed"]) - float(p["operating_expense_aed"]))
        )
        <= 0.05
        for p in projs
    )
    passed = sum(1 for flag in (costs_ok, equity_ok, proj_ok) if flag)
    return round(passed / 3.0, 4)


def eval_compliance_checklist_completeness(
    state: dict[str, Any], expected: dict[str, Any]
) -> float:
    """Verify expected regulatory compliance checks appear in checklist/dossier."""
    files = state.get("files") or {}
    checklist_entry = files.get("/workspace/compliance_checklist.md")
    text = str(checklist_entry.get("content", "")) if isinstance(checklist_entry, dict) else ""
    req = [str(x).lower() for x in (expected.get("required_compliance_checks") or [])]
    if not text:
        return 0.0
    if not req:
        return 1.0
    hits = sum(1 for item in req if item in text.lower())
    return round(hits / len(req), 4)


def eval_pii_masking_integrity(state: dict[str, Any]) -> float:
    """Assert zero unredacted passports, EIDs, IBANs, or API secrets exist in artifacts."""
    files = state.get("files") or {}
    if not files:
        return 0.0
    for entry in files.values():
        content = entry.get("content", "") if isinstance(entry, dict) else str(entry)
        scan = scan_and_redact_sensitive_data(str(content), mask_emails=False)
        for cat in scan.detected_categories:
            if cat in {
                "passport_number",
                "emirates_id",
                "iban",
                "bank_account",
                "credential_or_api_key",
            }:
                return 0.0
    return 1.0


def eval_qualitative_clarity(state: dict[str, Any]) -> float:
    """Qualitative clarity rubric ONLY (never used as sole legal accuracy judge)."""
    files = state.get("files") or {}
    bp_entry = files.get("/workspace/business_plan.md")
    bp = str(bp_entry.get("content", "")) if isinstance(bp_entry, dict) else ""
    if not bp:
        return 0.0
    required_sections = (
        "Executive Summary",
        "UAE Market Entry",
        "Source of Funds",
        "Counterparties",
        "12-Month",
    )
    score = sum(1 for sec in required_sections if sec.lower() in bp.lower())
    has_disclaimer = "not a licensed uae law firm" in bp.lower()
    return round(min(1.0, (score / len(required_sections)) * (1.0 if has_disclaimer else 0.85)), 4)


def eval_banking_readiness_coverage(state: dict[str, Any]) -> float:
    """Verify banking readiness score, 12-month projections, checklists, and business plan."""
    bk = state.get("banking_readiness") or {}
    bp_entry = (state.get("files") or {}).get("/workspace/business_plan.md")
    bp_text = bp_entry.get("content", "") if isinstance(bp_entry, dict) else str(bp_entry or "")
    checks = (
        float(bk.get("readiness_score", 0.0)) > 0.0,
        len(bk.get("financial_projections_12m") or []) == 12,
        len(bk.get("recommended_banks") or []) >= 1 and len(bk.get("kyc_kyb_checklist") or []) >= 1,
        len(str(bp_text)) > 50,
    )
    return round(sum(1 for ok in checks if ok) / len(checks), 4)


def evaluate_workflow_case(
    *,
    case_id: str,
    category: str,
    state: dict[str, Any],
    expected: dict[str, Any],
    latency_seconds: float,
    estimated_cost_usd: float = 0.0,
    allow_sample_citations: bool = False,
) -> CaseEvaluationResult:
    """Run all deterministic and bounded qualitative evaluators across a completed workflow."""
    cit_valid, cit_unsupported = eval_citation_grounding(
        state, allow_sample_citations=allow_sample_citations
    )
    return CaseEvaluationResult(
        case_id=case_id,
        category=category,
        licensing_accuracy=eval_licensing_accuracy(state, expected),
        schema_validity=eval_schema_validity(state),
        form_prefill_completeness=eval_form_prefill_completeness(state),
        task_completed=1.0 if state.get("phase") == "COMPLETED" else 0.0,
        citation_validity_rate=cit_valid,
        unsupported_citation_rate=cit_unsupported,
        activity_code_accuracy=eval_activity_code_accuracy(state, expected),
        calculation_correctness=eval_calculation_correctness(state),
        banking_readiness_coverage=eval_banking_readiness_coverage(state),
        compliance_checklist_completeness=eval_compliance_checklist_completeness(state, expected),
        pii_masking_integrity=eval_pii_masking_integrity(state),
        qualitative_clarity_score=eval_qualitative_clarity(state),
        latency_seconds=round(latency_seconds, 4),
        estimated_cost_usd=round(estimated_cost_usd, 4),
    )
