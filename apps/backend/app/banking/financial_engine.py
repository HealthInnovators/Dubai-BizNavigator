"""Deterministic 12-month UAE startup financial calculation engine (zero black-box math)."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AssumptionSource = Literal["user_provided", "ai_assumed"]


def _default_assumption_sources() -> dict[str, AssumptionSource]:
    return {
        "initial_capital_aed": "ai_assumed",
        "month_1_revenue_aed": "ai_assumed",
        "monthly_revenue_growth_rate": "ai_assumed",
        "cogs_pct_of_revenue": "ai_assumed",
        "monthly_payroll_aed": "ai_assumed",
        "monthly_rent_aed": "ai_assumed",
        "annual_licensing_expense_aed": "ai_assumed",
        "monthly_other_opex_aed": "ai_assumed",
        "ar_days": "ai_assumed",
        "ap_days": "ai_assumed",
    }


class FinancialAssumptions(BaseModel):
    """Editable financial assumptions cleanly distinguishing user figures vs AI estimates."""

    initial_capital_aed: float = Field(default=100_000.0, ge=0.0)
    month_1_revenue_aed: float = Field(default=20_000.0, ge=0.0)
    monthly_revenue_growth_rate: float = Field(default=0.10, ge=-0.5, le=1.0)
    cogs_pct_of_revenue: float = Field(default=0.18, ge=0.0, le=0.95)
    monthly_payroll_aed: float = Field(default=12_000.0, ge=0.0)
    monthly_rent_aed: float = Field(default=2_500.0, ge=0.0)
    annual_licensing_expense_aed: float = Field(default=28_000.0, ge=0.0)
    monthly_other_opex_aed: float = Field(default=3_000.0, ge=0.0)
    ar_days: float = Field(default=30.0, ge=0.0, le=180.0)
    ap_days: float = Field(default=15.0, ge=0.0, le=180.0)
    staff_headcount: int = Field(default=2, ge=1, le=500)
    assumption_sources: dict[str, AssumptionSource] = Field(
        default_factory=_default_assumption_sources
    )

    def with_user_edits(self, overrides: dict[str, float | int]) -> FinancialAssumptions:
        """Return updated assumptions marking every edited field strictly `user_provided`."""
        data = self.model_dump()
        sources = dict(self.assumption_sources)
        for key, val in overrides.items():
            if key in data and key != "assumption_sources":
                data[key] = val
                sources[key] = "user_provided"
        data["assumption_sources"] = sources
        return FinancialAssumptions.model_validate(data)


class MonthlyFinancialDetail(BaseModel):
    """Single month across Revenue, COGS, OpEx, Payroll, Rent, Licensing, P&L, WC & Cash Flow."""

    month: int = Field(ge=1, le=12)
    revenue_aed: float
    cost_of_goods_sold_aed: float
    gross_profit_aed: float
    payroll_aed: float
    rent_aed: float
    licensing_expenses_aed: float
    other_opex_aed: float
    total_operating_expenses_aed: float
    net_profit_loss_aed: float
    accounts_receivable_aed: float
    accounts_payable_aed: float
    working_capital_aed: float
    net_cash_flow_aed: float
    closing_cash_balance_aed: float


class FinancialModelResult(BaseModel):
    """Complete deterministic 12-month financial model with annual totals & consistency check."""

    assumptions: FinancialAssumptions
    monthly: list[MonthlyFinancialDetail]
    annual_revenue_aed: float
    annual_cogs_aed: float
    annual_gross_profit_aed: float
    annual_payroll_aed: float
    annual_rent_aed: float
    annual_licensing_expenses_aed: float
    annual_other_opex_aed: float
    annual_operating_expenses_aed: float
    annual_net_profit_loss_aed: float
    ending_working_capital_aed: float
    ending_cash_balance_aed: float
    mathematically_consistent: bool
    consistency_notes: list[str] = Field(default_factory=list)


def calculate_financial_projections(assumptions: FinancialAssumptions) -> FinancialModelResult:
    """Compute exact 12-month P&L, Working Capital & Cash-Flow statements deterministically."""
    monthly_rows: list[MonthlyFinancialDetail] = []
    cash = float(assumptions.initial_capital_aed)
    prev_wc = 0.0
    monthly_lic_amort = round(assumptions.annual_licensing_expense_aed / 12.0, 2)

    for m in range(1, 13):
        rev = round(
            assumptions.month_1_revenue_aed
            * ((1.0 + assumptions.monthly_revenue_growth_rate) ** (m - 1)),
            2,
        )
        cogs = round(rev * assumptions.cogs_pct_of_revenue, 2)
        gp = round(rev - cogs, 2)

        payroll = round(assumptions.monthly_payroll_aed, 2)
        rent = round(assumptions.monthly_rent_aed, 2)
        # Apply remainder on month 12 so sum(12 months) == annual_licensing_expense_aed exactly
        lic_exp = (
            round(assumptions.annual_licensing_expense_aed - monthly_lic_amort * 11.0, 2)
            if m == 12
            else monthly_lic_amort
        )
        other_opex = round(assumptions.monthly_other_opex_aed, 2)
        tot_opex = round(payroll + rent + lic_exp + other_opex, 2)
        pnl = round(gp - tot_opex, 2)

        ar = round(rev * (assumptions.ar_days / 30.0), 2)
        ap = round((cogs + other_opex) * (assumptions.ap_days / 30.0), 2)
        wc = round(ar - ap, 2)
        delta_wc = round(wc - prev_wc, 2)
        net_cf = round(pnl - delta_wc, 2)
        cash = round(cash + net_cf, 2)
        prev_wc = wc

        monthly_rows.append(
            MonthlyFinancialDetail(
                month=m,
                revenue_aed=rev,
                cost_of_goods_sold_aed=cogs,
                gross_profit_aed=gp,
                payroll_aed=payroll,
                rent_aed=rent,
                licensing_expenses_aed=lic_exp,
                other_opex_aed=other_opex,
                total_operating_expenses_aed=tot_opex,
                net_profit_loss_aed=pnl,
                accounts_receivable_aed=ar,
                accounts_payable_aed=ap,
                working_capital_aed=wc,
                net_cash_flow_aed=net_cf,
                closing_cash_balance_aed=cash,
            )
        )

    model = FinancialModelResult(
        assumptions=assumptions,
        monthly=monthly_rows,
        annual_revenue_aed=round(sum(r.revenue_aed for r in monthly_rows), 2),
        annual_cogs_aed=round(sum(r.cost_of_goods_sold_aed for r in monthly_rows), 2),
        annual_gross_profit_aed=round(sum(r.gross_profit_aed for r in monthly_rows), 2),
        annual_payroll_aed=round(sum(r.payroll_aed for r in monthly_rows), 2),
        annual_rent_aed=round(sum(r.rent_aed for r in monthly_rows), 2),
        annual_licensing_expenses_aed=round(sum(r.licensing_expenses_aed for r in monthly_rows), 2),
        annual_other_opex_aed=round(sum(r.other_opex_aed for r in monthly_rows), 2),
        annual_operating_expenses_aed=round(
            sum(r.total_operating_expenses_aed for r in monthly_rows), 2
        ),
        annual_net_profit_loss_aed=round(sum(r.net_profit_loss_aed for r in monthly_rows), 2),
        ending_working_capital_aed=monthly_rows[-1].working_capital_aed,
        ending_cash_balance_aed=monthly_rows[-1].closing_cash_balance_aed,
        mathematically_consistent=True,
    )
    ok, notes = verify_mathematical_consistency(model)
    return model.model_copy(update={"mathematically_consistent": ok, "consistency_notes": notes})


def verify_mathematical_consistency(model: FinancialModelResult) -> tuple[bool, list[str]]:
    """Verify every P&L, OpEx, Working Capital & Cash-Flow equation balances cleanly."""
    notes: list[str] = []
    running_cash = float(model.assumptions.initial_capital_aed)
    for row in model.monthly:
        if abs((row.revenue_aed - row.cost_of_goods_sold_aed) - row.gross_profit_aed) > 0.02:
            notes.append(f"Month {row.month}: Gross profit != revenue - COGS")
        opex_sum = row.payroll_aed + row.rent_aed + row.licensing_expenses_aed + row.other_opex_aed
        if abs(opex_sum - row.total_operating_expenses_aed) > 0.02:
            notes.append(f"Month {row.month}: Operating expenses != component sum")
        if (
            abs((row.gross_profit_aed - row.total_operating_expenses_aed) - row.net_profit_loss_aed)
            > 0.02
        ):
            notes.append(f"Month {row.month}: Net P&L != gross_profit - opex")
        if (
            abs((row.accounts_receivable_aed - row.accounts_payable_aed) - row.working_capital_aed)
            > 0.02
        ):
            notes.append(f"Month {row.month}: Working capital != AR - AP")
        running_cash = round(running_cash + row.net_cash_flow_aed, 2)
        if abs(running_cash - row.closing_cash_balance_aed) > 0.05:
            notes.append(f"Month {row.month}: Cash balance drift")

    if (
        abs((model.annual_revenue_aed - model.annual_cogs_aed) - model.annual_gross_profit_aed)
        > 0.10
    ):
        notes.append("Annual gross profit mismatch")
    if (
        abs(
            (model.annual_gross_profit_aed - model.annual_operating_expenses_aed)
            - model.annual_net_profit_loss_aed
        )
        > 0.10
    ):
        notes.append("Annual net P&L mismatch")

    return len(notes) == 0, notes
