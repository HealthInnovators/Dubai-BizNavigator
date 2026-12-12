"""Workspace-specific UAE compliance calendar & reminder schedule generator."""

from __future__ import annotations

from datetime import date, timedelta

from pydantic import BaseModel, Field

from app.compliance.assessment_engine import ComplianceDomainReport


class ComplianceCalendarEntry(BaseModel):
    """Single tracked statutory obligation on a workspace's compliance calendar."""

    code: str
    category: str
    requirement: str
    responsible_party: str
    due_date: date
    status: str = "upcoming"
    applicable_authority: str
    evidence_source: str
    reminder_schedule: list[int] = Field(default_factory=lambda: [30, 14, 7, 1])
    notify_email: bool = True
    notify_in_app: bool = True


def generate_workspace_compliance_calendar(
    report: ComplianceDomainReport,
    *,
    reference_date: date | None = None,
) -> list[ComplianceCalendarEntry]:
    """Build concrete statutory deadlines across CT, VAT, UBO, AML & Licence renewals."""
    today = reference_date or date.today()
    prof = report.evaluated_profile
    inc_date = prof.incorporation_date
    entries: list[ComplianceCalendarEntry] = []

    # 1. UBO Register Declaration (within 60 days of incorporation)
    ubo_due = inc_date + timedelta(days=60)
    entries.append(
        ComplianceCalendarEntry(
            code="UBO_INITIAL_FILING",
            category="ubo",
            requirement="File Initial Ultimate Beneficial Owner (UBO) Register (>=25%) under Cabinet Res. 109/2023",
            responsible_party="Founder / Corporate Secretary",
            due_date=ubo_due,
            status="overdue" if ubo_due < today else "upcoming",
            applicable_authority=report.ubo.authority,
            evidence_source=report.ubo.official_source_url,
            reminder_schedule=[30, 14, 7, 1],
        )
    )

    # 2. Corporate Tax Registration & Annual Return
    ct_reg_due = inc_date + timedelta(days=90)
    entries.append(
        ComplianceCalendarEntry(
            code="CT_REGISTRATION",
            category="corporate_tax",
            requirement="Complete FTA EmaraTax Corporate Tax Registration (Mandatory for UAE Entities)",
            responsible_party="Founder / Finance Advisor",
            due_date=ct_reg_due,
            status="overdue" if ct_reg_due < today else "upcoming",
            applicable_authority="UAE Federal Tax Authority (FTA)",
            evidence_source=report.corporate_tax.official_source_url,
            reminder_schedule=[30, 14, 7, 1],
        )
    )
    entries.append(
        ComplianceCalendarEntry(
            code="CT_ANNUAL_RETURN",
            category="corporate_tax",
            requirement=(
                f"File Annual Corporate Tax Return & Settle Liability "
                f"(Applicable rate={report.corporate_tax.applicable_tax_rate:.0%})"
            ),
            responsible_party="Tax Agent / CFO",
            due_date=report.corporate_tax.filing_deadline,
            status="upcoming",
            applicable_authority="UAE Federal Tax Authority (FTA)",
            evidence_source=report.corporate_tax.official_source_url,
            reminder_schedule=[60, 30, 14, 7],
        )
    )

    # 3. VAT Registration / Monitoring
    vat_due = (
        inc_date + timedelta(days=30)
        if report.vat.status == "MANDATORY_REGISTRATION"
        else (inc_date + timedelta(days=90))
    )
    vat_req = (
        "Submit Mandatory FTA VAT Registration (Taxable supplies >= AED 375,000)"
        if report.vat.status == "MANDATORY_REGISTRATION"
        else "Review rolling 12-month taxable supplies against AED 375k/187.5k VAT thresholds"
    )
    entries.append(
        ComplianceCalendarEntry(
            code="VAT_COMPLIANCE_CHECK",
            category="vat",
            requirement=vat_req,
            responsible_party="Finance Lead",
            due_date=vat_due,
            status="action_required"
            if report.vat.status == "MANDATORY_REGISTRATION"
            else "upcoming",
            applicable_authority="UAE Federal Tax Authority (FTA)",
            evidence_source=report.vat.official_source_url,
            reminder_schedule=[14, 7, 3, 1],
        )
    )

    # 4. AML / KYC Onboarding Verification
    entries.append(
        ComplianceCalendarEntry(
            code="AML_KYC_PROGRAM",
            category="aml_kyc",
            requirement="Complete AML/KYC Screening Policy & Counterparty Verification Setup",
            responsible_party="Compliance Officer / Founder",
            due_date=inc_date + timedelta(days=45),
            status="upcoming",
            applicable_authority=report.aml_kyc.authority,
            evidence_source=report.aml_kyc.official_source_url,
            reminder_schedule=[14, 7, 1],
        )
    )

    # 5. Annual Trade Licence Renewal (1 year minus 1 day from incorporation)
    try:
        renewal_due = date(inc_date.year + 1, inc_date.month, inc_date.day)
    except ValueError:
        renewal_due = date(inc_date.year + 1, 2, 28)
    entries.append(
        ComplianceCalendarEntry(
            code="TRADE_LICENCE_RENEWAL",
            category="licensing",
            requirement=f"Renew {prof.jurisdiction} Trade Licence, Establishment Card & Workspace Lease",
            responsible_party="Operations / Founder",
            due_date=renewal_due,
            status="upcoming",
            applicable_authority=prof.jurisdiction,
            evidence_source=report.licensing_and_post_incorporation.official_source_url,
            reminder_schedule=[60, 30, 14, 7],
        )
    )

    return entries
