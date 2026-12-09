"""17-Section Corporate Bank-Ready Business Plan generator and pure-PDF exporter."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from app.banking.financial_engine import FinancialModelResult


class BankReadyBusinessPlan(BaseModel):
    """All 17 required sections explicitly structured and formatted for corporate bank KYB."""

    title: str
    sections: dict[str, str] = Field(default_factory=dict)
    markdown: str
    financial_summary: dict[str, Any] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


REQUIRED_17_SECTIONS: tuple[str, ...] = (
    "1. Executive Summary",
    "2. Company Overview",
    "3. Founder Profiles",
    "4. Business Model",
    "5. Products and Services",
    "6. Market Entry Strategy",
    "7. UAE Market Opportunity",
    "8. Customer Acquisition Strategy",
    "9. Revenue Model",
    "10. Operating Expenses",
    "11. Staffing Requirements",
    "12. Twelve-Month Financial Projections",
    "13. Cash-Flow Projections",
    "14. Capital Requirements",
    "15. Source-of-Funds Explanation",
    "16. Risk Assessment",
    "17. Compliance Framework",
)


def generate_17_section_business_plan(
    *,
    company_name: str,
    industry_sector: str,
    business_description: str,
    entity_legal_form: str,
    target_authority: str,
    jurisdiction_pathway: str,
    trade_name: str,
    founders_summary: list[str],
    activity_titles: list[str],
    expected_counterparties: list[str],
    recommended_banks: list[str],
    financials: FinancialModelResult,
    source_of_funds_notes: str = "",
) -> BankReadyBusinessPlan:
    """Assemble a transparent 17-section business plan tying user inputs cleanly to deterministic math."""
    assump = financials.assumptions
    sources = assump.assumption_sources
    cp_text = (
        ", ".join(expected_counterparties)
        if expected_counterparties
        else "Enterprise B2B clients across GCC, EU, and UK corridors"
    )
    founders_txt = (
        "\n".join(f"- {f}" for f in founders_summary)
        if founders_summary
        else "- Lead Founder & Authorized Signatory (KYC uploaded & verified)"
    )
    acts_txt = ", ".join(activity_titles) if activity_titles else industry_sector
    banks_txt = ", ".join(recommended_banks) if recommended_banks else "Wio Business / Emirates NBD"

    proj_lines = "\n".join(
        f"| M{r.month:02d} | {r.revenue_aed:,.0f} | {r.cost_of_goods_sold_aed:,.0f} | "
        f"{r.total_operating_expenses_aed:,.0f} | {r.net_profit_loss_aed:,.0f} | "
        f"{r.working_capital_aed:,.0f} | {r.net_cash_flow_aed:,.0f} | {r.closing_cash_balance_aed:,.0f} |"
        for r in financials.monthly
    )

    sections: dict[str, str] = {
        "1. Executive Summary": (
            f"{company_name} (Proposed Trade Name: {trade_name}) is establishing as a "
            f"{entity_legal_form} under {target_authority} ({jurisdiction_pathway}) focusing on {industry_sector}. "
            f"Year-1 modeled revenue is AED {financials.annual_revenue_aed:,.0f} against initial equity capital of "
            f"AED {assump.initial_capital_aed:,.0f}. Target corporate banking partners: {banks_txt}."
        ),
        "2. Company Overview": (
            f"- Legal Structure: {entity_legal_form}\n"
            f"- Licensing Authority: {target_authority} ({jurisdiction_pathway})\n"
            f"- Licensed Activities: {acts_txt}\n"
            f"- Description: {business_description or f'Operating company in {industry_sector}.'}"
        ),
        "3. Founder Profiles": founders_txt,
        "4. Business Model": (
            f"Operates within {industry_sector} via commercial activity track '{acts_txt}'. "
            f"Customer billing relies on documented commercial contracts, digital invoicing, and "
            f"traceable SWIFT/UAEFTS banking settlement."
        ),
        "5. Products and Services": (
            f"Core offering encompasses {acts_txt}, delivered under SLA-backed commercial terms."
        ),
        "6. Market Entry Strategy": (
            "Phased UAE launch: Phase 1 licensing & Establishment Card, Phase 2 corporate bank onboarding "
            f"({banks_txt}), and Phase 3 commercial client activation across {cp_text}."
        ),
        "7. UAE Market Opportunity": (
            "Dubai serves as an international MENASA hub with digital infrastructure, 100% foreign commercial "
            "ownership eligibility, and strategic access across GCC enterprise corridors."
        ),
        "8. Customer Acquisition Strategy": (
            f"Direct B2B commercial outreach, ecosystem partnerships, and enterprise onboarding targeting {cp_text}."
        ),
        "9. Revenue Model": (
            f"Month-1 baseline revenue AED {assump.month_1_revenue_aed:,.0f} "
            f"({sources.get('month_1_revenue_aed', 'ai_assumed')}) scaling at "
            f"{assump.monthly_revenue_growth_rate:.1%}/mo "
            f"({sources.get('monthly_revenue_growth_rate', 'ai_assumed')}); "
            f"AR terms {assump.ar_days:.0f} days ({sources.get('ar_days', 'ai_assumed')})."
        ),
        "10. Operating Expenses": (
            f"Annual COGS AED {financials.annual_cogs_aed:,.0f} ({assump.cogs_pct_of_revenue:.1%} of revenue), "
            f"Payroll AED {financials.annual_payroll_aed:,.0f}, Rent/Workspace AED {financials.annual_rent_aed:,.0f}, "
            f"Licensing AED {financials.annual_licensing_expenses_aed:,.0f}, and Other OpEx AED {financials.annual_other_opex_aed:,.0f}."
        ),
        "11. Staffing Requirements": (
            f"Year-1 planned headcount: {assump.staff_headcount} employee(s)/founder visa(s) funded within "
            f"monthly payroll budget of AED {assump.monthly_payroll_aed:,.0f} ({sources.get('monthly_payroll_aed', 'ai_assumed')})."
        ),
        "12. Twelve-Month Financial Projections": (
            "| Month | Revenue | COGS | Total OpEx | Net P&L | Working Cap | Net CF | Cash Balance |\n"
            "|---|---|---|---|---|---|---|---|\n"
            f"{proj_lines}\n\n"
            f"**Annual Totals:** Revenue AED {financials.annual_revenue_aed:,.0f} | "
            f"Gross Profit AED {financials.annual_gross_profit_aed:,.0f} | "
            f"Operating Expenses AED {financials.annual_operating_expenses_aed:,.0f} | "
            f"Net Operating P&L AED {financials.annual_net_profit_loss_aed:,.0f}"
        ),
        "13. Cash-Flow Projections": (
            f"Opening Cash Balance: AED {assump.initial_capital_aed:,.0f} | "
            f"Ending Cash Balance (Month 12): AED {financials.ending_cash_balance_aed:,.0f} | "
            f"Ending Working Capital: AED {financials.ending_working_capital_aed:,.0f}."
        ),
        "14. Capital Requirements": (
            f"Total initial capitalization: AED {assump.initial_capital_aed:,.0f} "
            f"({sources.get('initial_capital_aed', 'ai_assumed')}), covering AED {assump.annual_licensing_expense_aed:,.0f} "
            "incorporation/licensing overhead plus initial working capital runway."
        ),
        "15. Source-of-Funds Explanation": (
            source_of_funds_notes
            or f"Capital injected via founder equity contribution (AED {assump.initial_capital_aed:,.0f}), "
            "evidenced by 6 months of stamped personal/corporate bank statements and capital resolution."
        ),
        "16. Risk Assessment": (
            "Key risks mitigated: (a) slower bank KYC onboarding mitigated by preparing multi-bank Tier-1 & digital "
            "packages early; (b) AR collection lag mitigated via 30-day invoicing terms & working capital buffer; "
            "(c) regulatory changes monitored continuously via Dubai BizNavigator Research Engine."
        ),
        "17. Compliance Framework": (
            "Structured around UAE Corporate Tax (9% / QFZP evaluation where eligible), UAE VAT registration tracking "
            "(mandatory > AED 375,000 taxable supplies), Cabinet Resolution 109/2023 UBO register maintenance, "
            "and AML/counterparty screening."
        ),
    }

    md_parts = [
        f"# Corporate Bank-Ready Business Plan — {company_name}",
        "",
        "> Assumption Attribution: Distinguish `user_provided` inputs vs `ai_assumed` estimates clearly. "
        "This document prepares banking KYB submissions and does not guarantee bank account approval.",
        "",
    ]
    for heading in REQUIRED_17_SECTIONS:
        md_parts.append(f"## {heading}")
        md_parts.append(sections[heading])
        md_parts.append("")

    return BankReadyBusinessPlan(
        title=f"Bank-Ready Business Plan — {company_name}",
        sections=sections,
        markdown="\n".join(md_parts),
        financial_summary={
            "annual_revenue_aed": financials.annual_revenue_aed,
            "annual_operating_expenses_aed": financials.annual_operating_expenses_aed,
            "annual_net_profit_loss_aed": financials.annual_net_profit_loss_aed,
            "ending_cash_balance_aed": financials.ending_cash_balance_aed,
            "mathematically_consistent": financials.mathematically_consistent,
        },
    )


def render_business_plan_pdf_bytes(plan: BankReadyBusinessPlan) -> bytes:
    """Export all 17 business plan sections cleanly into a valid multi-page PDF 1.4 binary."""
    raw_lines: list[str] = [plan.title, "=" * 60]
    for heading in REQUIRED_17_SECTIONS:
        raw_lines.append("")
        raw_lines.append(heading)
        for line in plan.sections[heading].splitlines():
            clean = line.replace("|", " ").strip()
            # Wrap long lines cleanly around 88 chars for readable PDF page width
            while len(clean) > 88:
                split_idx = clean.rfind(" ", 0, 88)
                if split_idx <= 0:
                    split_idx = 88
                raw_lines.append(clean[:split_idx])
                clean = clean[split_idx:].strip()
            raw_lines.append(clean)

    lines_per_page = 42
    pages_lines = [
        raw_lines[i : i + lines_per_page] for i in range(0, max(1, len(raw_lines)), lines_per_page)
    ]

    # Object 1: Catalog, Object 2: Pages, Object 3: Font, then pairs (Page + Content Stream)
    page_obj_ids: list[int] = []
    extra_objs: list[bytes] = []
    next_id = 4
    for p_lines in pages_lines:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_obj_ids.append(page_id)

        escaped = [
            ln.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") for ln in p_lines
        ]
        ops = ["BT", "/F1 9 Tf", "45 755 Td", "15 TL"]
        for i, ln in enumerate(escaped):
            ops.append(f"({ln}) Tj" if i == 0 else f"T* ({ln}) Tj")
        ops.append("ET")
        stream = "\n".join(ops).encode("latin-1", errors="replace")

        extra_objs.append(
            f"{page_id} 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >> endobj\n".encode(
                "ascii"
            )
        )
        extra_objs.append(
            f"{content_id} 0 obj << /Length {len(stream)} >> stream\n".encode("ascii")
            + stream
            + b"\nendstream endobj\n"
        )

    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects: list[bytes] = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        f"2 0 obj << /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >> endobj\n".encode(
            "ascii"
        ),
        b"3 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
        *extra_objs,
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)
    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("ascii"))
    pdf.extend(
        f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode(
            "ascii"
        )
    )
    return bytes(pdf)
