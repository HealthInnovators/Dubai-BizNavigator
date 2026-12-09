"""7-Step Phase 12 Regulatory Change Management pipeline preserving historical assessments."""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel

from app.compliance.assessment_engine import ComplianceAssessmentProfile

ChangeDomain = Literal[
    "corporate_tax",
    "vat",
    "ubo",
    "aml_kyc",
    "esr",
    "licensing",
]


class RegulatoryChangeEvaluation(BaseModel):
    """Structured Phase 12 Section 6 impact assessment (preserves previous assessments)."""

    affected_regulations: list[ChangeDomain]
    affected_workspace_ids: list[str]
    potential_impact_level: Literal["high", "medium", "low"]
    alert_summary: str
    potential_consequences: str
    recommended_human_action: str
    preserves_prior_assessments: bool = True


def _identify_affected_regulations(change_title: str, change_summary: str) -> list[ChangeDomain]:
    txt = f"{change_title} {change_summary}".lower()
    domains: list[ChangeDomain] = []
    if any(k in txt for k in ("corporate tax", "qfzp", "small business relief", "decree-law 47")):
        domains.append("corporate_tax")
    if "vat" in txt or "375,000" in txt or "187,500" in txt:
        domains.append("vat")
    if any(k in txt for k in ("ubo", "beneficial owner", "109/2023", "109 of 2023")):
        domains.append("ubo")
    if any(k in txt for k in ("aml", "kyc", "goaml", "dnfbp")):
        domains.append("aml_kyc")
    if any(k in txt for k in ("esr", "economic substance", "98/2024", "57/2020")):
        domains.append("esr")
    if any(k in txt for k in ("licence", "license", "ejari", "det", "dmcc", "difc", "dic", "fee")):
        domains.append("licensing")
    return domains or ["licensing"]


def evaluate_regulatory_change_impact(
    *,
    authority: str,
    title: str,
    change_summary: str,
    source_url: str,
    effective_date: date | None,
    candidate_workspaces: list[tuple[str, ComplianceAssessmentProfile]],
) -> RegulatoryChangeEvaluation:
    """Execute Steps 1-7: map update to affected domains & profiles while preserving history."""
    affected_regs = _identify_affected_regulations(title, change_summary)
    auth_low = authority.lower()
    is_federal = any(
        k in auth_low for k in ("fta", "federal tax", "ministry", "moec", "government", "federal")
    )

    affected_ws_ids: list[str] = []
    for ws_id, prof in candidate_workspaces:
        jur_low = prof.jurisdiction.lower()
        acts_low = " ".join(prof.business_activities).lower()

        if is_federal:
            if (
                "vat" in affected_regs
                and prof.expected_annual_revenue_aed < 150_000.0
                and "mandatory" not in change_summary.lower()
            ):
                # Low-revenue VAT tweak may still warrant monitoring if near voluntary band
                if "187,500" not in change_summary and "threshold" not in change_summary.lower():
                    continue
            if (
                "esr" in affected_regs
                and prof.incorporation_date > date(2022, 12, 31)
                and "qfzp" not in change_summary.lower()
            ):
                # Post-2022 entities are unaffected by standalone legacy ESR changes unless QFZP mentioned
                continue
            affected_ws_ids.append(ws_id)
        else:
            if (
                auth_low in jur_low
                or jur_low in auth_low
                or any(
                    k in jur_low and k in auth_low
                    for k in ("det", "dmcc", "difc", "dic", "ifza", "adgm")
                )
            ):
                affected_ws_ids.append(ws_id)
            elif any(tok in acts_low for tok in auth_low.split()):
                affected_ws_ids.append(ws_id)

    high_impact = any(d in {"corporate_tax", "vat", "ubo", "aml_kyc"} for d in affected_regs)
    eff_str = effective_date.isoformat() if effective_date else "announced effective date"
    consequences = (
        f"Regulatory update from {authority} (effective {eff_str}) affects {', '.join(affected_regs)}. "
        "Potential consequences include revised tax threshold or QFZP eligibility, updated filing deadlines, "
        "statutory penalty exposure if missed, or revised authority fee/audit duties. "
        "Prior compliance assessments remain preserved as immutable audit snapshots pending human review."
    )

    return RegulatoryChangeEvaluation(
        affected_regulations=affected_regs,
        affected_workspace_ids=affected_ws_ids,
        potential_impact_level="high" if high_impact else "medium",
        alert_summary=f"[{authority}] {title} — {change_summary} (Source: {source_url})",
        potential_consequences=consequences,
        recommended_human_action=(
            "Compliance advisor or founder review required to acknowledge regulatory delta and optionally run a new versioned assessment; previous assessments are preserved."
        ),
        preserves_prior_assessments=True,
    )
