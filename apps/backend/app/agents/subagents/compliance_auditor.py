"""Subagent 5: compliance-auditor — read-only verifier able to reject flawed artifacts."""

from __future__ import annotations

from typing import Any

from deepagents.middleware.subagents import SubAgent

from app.agents.contracts import (
    AgentContract,
    AgentExecutionLimits,
    AgentName,
    AuditFinding,
    ComplianceAuditInput,
    ComplianceAuditResult,
)
from app.agents.controls import ExecutionControlConfig, execute_with_controls
from app.agents.vfs import make_agent_filesystem_permissions
from app.tools.audit_tools import (
    detect_unredacted_pii,
    detect_unsupported_legal_or_tax_claims,
    extract_and_validate_markdown_urls,
)
from app.tools.regulatory_tools import is_official_uae_url

COMPLIANCE_AUDITOR_PROMPT = (
    "You are compliance-auditor, a read-only regulatory and security QA critic. "
    "Audit licensing recommendations, citation URLs, cost estimates, activity mappings, "
    "JSON schemas, unsupported legal/tax claims, and PII masking across all /workspace files. "
    "Reject or return artifacts with CHANGES_REQUIRED when any critical defect exists."
)


def _audit_workspace(payload: ComplianceAuditInput) -> ComplianceAuditResult:
    findings: list[AuditFinding] = []
    unsupported_claims: list[str] = []

    citation_ok = True
    cost_ok = True
    activity_ok = True
    schema_ok = True
    pii_ok = True

    # 1. Inspect LicensingRecommendation (mandatory in full setup workflow; skipped for standalone research)
    rec = payload.licensing_recommendation
    is_standalone_research = payload.workflow_id == "regulatory-research"
    if rec is None and not is_standalone_research:
        schema_ok = False
        findings.append(
            AuditFinding(
                severity="critical",
                check_name="licensing_recommendation_present",
                artifact_path="/workspace/licensing_matrix.md",
                message="LicensingRecommendation missing from workflow state.",
                remediation="Run licensing-strategist before Gate 1 or Gate 2.",
            )
        )
    elif rec is not None:
        valid_urls = [u for u in rec.official_source_urls if is_official_uae_url(u)]
        if not valid_urls:
            citation_ok = False
            findings.append(
                AuditFinding(
                    severity="critical",
                    check_name="official_source_urls",
                    artifact_path="/workspace/licensing_matrix.md",
                    message="No whitelisted official UAE portal URLs found in recommendation.",
                    remediation="Attach grounded official UAE URLs via regulatory-researcher.",
                )
            )
        for opt in rec.comparison_matrix:
            if opt.estimated_setup_cost_aed_max < opt.estimated_setup_cost_aed_min:
                cost_ok = False
                findings.append(
                    AuditFinding(
                        severity="critical",
                        check_name="cost_band_sanity",
                        artifact_path="/workspace/licensing_matrix.md",
                        message=f"Invalid cost band for {opt.authority_code}.",
                    )
                )
        if not rec.activity_mappings:
            activity_ok = False
            findings.append(
                AuditFinding(
                    severity="critical",
                    check_name="activity_mapping",
                    artifact_path="/workspace/licensing_matrix.md",
                    message="No commercial business activity mappings defined.",
                )
            )

    # 2. Inspect RegulatoryResearchResult & strict Phase 8 Citation Verification
    reg_res = payload.regulatory_research
    if reg_res is None or not reg_res.citations:
        citation_ok = False
        findings.append(
            AuditFinding(
                severity="critical",
                check_name="regulatory_citations",
                artifact_path="/workspace/regulatory_research.json",
                message="Regulatory research contains zero official citations.",
                remediation="Re-run regulatory-researcher over official UAE portals.",
            )
        )
    else:
        for cit in reg_res.citations:
            excerpt = (cit.supporting_excerpt or cit.summary or "").strip()
            if (
                not cit.verified
                or not is_official_uae_url(cit.url)
                or not cit.title.strip()
                or not cit.authority.strip()
                or not cit.retrieval_date.strip()
                or not excerpt
            ):
                citation_ok = False
                findings.append(
                    AuditFinding(
                        severity="critical",
                        check_name="citation_grounding_integrity",
                        artifact_path="/workspace/regulatory_research.json",
                        message=f"Incomplete or non-official regulatory citation detected: {cit.url}",
                        remediation="Exclude unverified claim or attach official authority URL, retrieval date, and excerpt.",
                    )
                )
        if reg_res.rejected_urls:
            findings.append(
                AuditFinding(
                    severity="warning",
                    check_name="non_official_urls_filtered",
                    artifact_path="/workspace/regulatory_research.json",
                    message=f"Filtered {len(reg_res.rejected_urls)} non-official URL(s) from results.",
                )
            )
        if reg_res.unverified_claims:
            findings.append(
                AuditFinding(
                    severity="info",
                    check_name="unverified_claims_excluded",
                    artifact_path="/workspace/regulatory_research.json",
                    message=(
                        f"Marked and excluded {len(reg_res.unverified_claims)} unverified claim(s) "
                        "from authoritative recommendations."
                    ),
                )
            )

    # 3. Inspect RegistrationPayload (Phase B artifacts)
    reg_payload = payload.registration_payload
    if reg_payload is not None:
        if len(reg_payload.trade_name_candidates) < 3 or not reg_payload.activity_codes:
            activity_ok = False
            schema_ok = False
            findings.append(
                AuditFinding(
                    severity="critical",
                    check_name="registration_payload_completeness",
                    artifact_path="/workspace/registration_payload.json",
                    message="Registration payload requires >=3 trade names and activity codes.",
                )
            )
        if reg_payload.validation_errors:
            schema_ok = False
            findings.append(
                AuditFinding(
                    severity="critical",
                    check_name="shareholding_sum_validation",
                    artifact_path="/workspace/registration_payload.json",
                    message="; ".join(reg_payload.validation_errors),
                    remediation="Correct founder/shareholder ownership percentages to total 100%.",
                )
            )

    # 4. Inspect BankingReadinessPackage
    bank_pkg = payload.banking_package
    if bank_pkg is not None:
        if len(bank_pkg.financial_projections_12m) != 12 or not bank_pkg.kyc_kyb_checklist:
            schema_ok = False
            findings.append(
                AuditFinding(
                    severity="critical",
                    check_name="banking_dossier_completeness",
                    artifact_path="/workspace/banking_readiness.json",
                    message="Banking package missing 12-month projections or KYC checklist.",
                )
            )

    # 5. Scan all VFS artifact contents for PII leaks, non-official Markdown links, & illegal guarantees
    for path, content in payload.vfs_snapshot.items():
        pii_hits = detect_unredacted_pii(content)
        if pii_hits:
            pii_ok = False
            findings.append(
                AuditFinding(
                    severity="critical",
                    check_name="pii_masking_check",
                    artifact_path=path,
                    message=f"Unredacted sensitive identifier detected: {', '.join(pii_hits)}",
                    remediation="Mask passport, Emirates ID, IBAN, and API key strings before saving.",
                )
            )
        bad_claims = detect_unsupported_legal_or_tax_claims(content)
        if bad_claims:
            unsupported_claims.extend(bad_claims)
            findings.append(
                AuditFinding(
                    severity="critical",
                    check_name="unsupported_legal_claim_guard",
                    artifact_path=path,
                    message=f"Unsupported legal/tax guarantee phrasing detected: {bad_claims}",
                    remediation="Replace absolute guarantees with qualified UAE authority guidance.",
                )
            )
        if path.endswith(".md"):
            _, bad_md_urls = extract_and_validate_markdown_urls(content)
            if bad_md_urls:
                citation_ok = False
                findings.append(
                    AuditFinding(
                        severity="critical",
                        check_name="markdown_url_whitelist",
                        artifact_path=path,
                        message=f"Unofficial URLs cited in Markdown: {', '.join(bad_md_urls)}",
                        remediation="Remove non-allowlisted URLs and cite official UAE domains only.",
                    )
                )

    has_critical = any(f.severity == "critical" for f in findings)
    if not pii_ok or unsupported_claims:
        verdict = "REJECTED"
    elif has_critical:
        verdict = "CHANGES_REQUIRED"
    else:
        verdict = "APPROVED"

    deductions = sum(25.0 if f.severity == "critical" else 5.0 for f in findings)
    score = max(0.0, min(100.0, 100.0 - deductions))

    return ComplianceAuditResult(
        verdict=verdict,
        quality_score=round(score, 1),
        citation_grounding_passed=citation_ok,
        cost_verification_passed=cost_ok,
        activity_mapping_passed=activity_ok,
        schema_validation_passed=schema_ok,
        pii_masking_passed=pii_ok,
        unsupported_claims_detected=unsupported_claims,
        findings=findings,
    )


async def execute_compliance_auditor(
    payload: ComplianceAuditInput,
    *,
    controls: ExecutionControlConfig,
) -> ComplianceAuditResult:
    """Execute read-only `compliance-auditor` verifying artifacts before HITL gates."""

    async def _run() -> ComplianceAuditResult:
        return _audit_workspace(payload)

    return await execute_with_controls(
        _run,
        timeout_seconds=controls.tool_timeout_seconds,
        max_retries=controls.max_retries,
        backoff_seconds=controls.retry_backoff_seconds,
        operation_name=AgentName.COMPLIANCE_AUDITOR.value,
    )


def get_compliance_auditor_contract() -> AgentContract:
    """Return read-only governance contract for `compliance-auditor`."""
    return AgentContract(
        name=AgentName.COMPLIANCE_AUDITOR,
        description="Read-only critic auditing citations, schemas, costs, claims, and PII masking.",
        input_schema="ComplianceAuditInput",
        output_schema="ComplianceAuditResult",
        allowed_tools=["read_file"],
        denied_tools=["write_file", "edit_file", "delete_file", "submit_portal_registration"],
        read_only_vfs=True,
        limits=AgentExecutionLimits(max_tool_calls=5, timeout_seconds=20.0, max_retries=1),
    )


def build_compliance_auditor_subagent(tools: list[Any] | None = None) -> SubAgent:
    """Build DeepAgents SubAgent descriptor with strict read-only VFS permissions."""
    return {
        "name": AgentName.COMPLIANCE_AUDITOR.value,
        "description": (
            "Read-only compliance verifier auditing citations, cost bands, activity mappings, "
            "JSON schemas, unsupported claims, and PII redaction."
        ),
        "system_prompt": COMPLIANCE_AUDITOR_PROMPT,
        "tools": tools or [],
        "permissions": make_agent_filesystem_permissions(read_only=True),
        "response_format": ComplianceAuditResult,
    }
