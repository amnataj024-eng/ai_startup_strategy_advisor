"""Deterministic financial engine. ALL numbers come from these Python formulas, never from the LLM."""
import math

import pandas as pd

from .models import FinancialAssumptions, FinancialPlan, MonthlyRow, YearSummary

ESTIMATE_NOTES = [
    "All figures are ESTIMATES generated from the assumptions shown, not forecasts or guarantees.",
    "New customers per month grow at the stated acquisition-growth rate; churn is applied to the existing base.",
    "Funding required = largest cumulative cash deficit (including start-up costs) plus a 20% safety buffer.",
    "Taxes are applied only to positive monthly profit; no loss carry-forward is modelled.",
]


def default_assumptions(profile: dict, budget: float, team_size: int, price=None) -> FinancialAssumptions:
    b2b = bool(profile.get("b2b"))
    base_new = max(8.0, min(60.0, 10 + budget / (6000 if b2b else 4000)))
    return FinancialAssumptions(
        price_per_customer_monthly=round(price or profile["price"], 2),
        initial_customers=8 if b2b else 30,
        base_new_customers_monthly=round(base_new / (2 if b2b else 1), 1),
        monthly_growth_pct=4.0,
        monthly_churn_pct=2.5 if b2b else 4.0,
        cogs_pct=25.0,
        marketing_pct_of_revenue=15.0,
        marketing_base_monthly=round(max(200.0, min(2000.0, budget * 0.03)), 0),
        tax_rate_pct=20.0,
        fixed_cost_growth_yearly_pct=10.0,
        customer_acquisition_cost=400.0 if b2b else 45.0,
        startup_costs={
            "Product development (MVP)": float(profile["dev_cost"]),
            "Legal and registration": 1500.0,
            "Branding and website": 2500.0,
            "Launch marketing": 3000.0,
            "Equipment and tools": 2000.0,
        },
        monthly_fixed_costs={
            "Team salaries": float(team_size) * 1500.0,
            "Software and infrastructure": 400.0,
            "Office and admin": 250.0,
            "Legal and accounting": 200.0,
        },
    )


def sanitize(a: FinancialAssumptions) -> FinancialAssumptions:
    """Clamp assumptions into sane ranges (guards against absurd LLM suggestions)."""
    d = a.model_dump()
    d["price_per_customer_monthly"] = max(0.5, min(d["price_per_customer_monthly"], 100000))
    d["initial_customers"] = max(0, min(d["initial_customers"], 100000))
    d["base_new_customers_monthly"] = max(0, min(d["base_new_customers_monthly"], 100000))
    d["customer_acquisition_cost"] = max(0, min(d["customer_acquisition_cost"], 100000))
    d["startup_costs"] = {k: max(0.0, float(v)) for k, v in d["startup_costs"].items()}
    d["monthly_fixed_costs"] = {k: max(0.0, float(v)) for k, v in d["monthly_fixed_costs"].items()}
    return FinancialAssumptions(**d)


def _round_up(x: float, step: float = 1000.0) -> float:
    return float(math.ceil(x / step) * step) if x > 0 else 0.0


def project(a: FinancialAssumptions, months: int = 36) -> FinancialPlan:
    a = sanitize(a)
    startup = sum(a.startup_costs.values())
    fixed0 = sum(a.monthly_fixed_costs.values())
    price = a.price_per_customer_monthly
    rows: list[MonthlyRow] = []
    customers, cumulative = float(a.initial_customers), -startup

    for m in range(1, months + 1):
        year_idx = (m - 1) // 12
        new = a.base_new_customers_monthly * (1 + a.monthly_growth_pct / 100) ** (m - 1)
        customers = customers * (1 - a.monthly_churn_pct / 100) + new
        revenue = customers * price
        cogs = revenue * a.cogs_pct / 100
        gross = revenue - cogs
        marketing = a.marketing_base_monthly + revenue * a.marketing_pct_of_revenue / 100
        opex = fixed0 * (1 + a.fixed_cost_growth_yearly_pct / 100) ** year_idx + marketing
        ebt = gross - opex
        net = ebt - max(0.0, ebt) * a.tax_rate_pct / 100
        cumulative += net
        rows.append(MonthlyRow(month=m, customers=round(customers, 1), revenue=round(revenue, 2),
                               cogs=round(cogs, 2), gross_profit=round(gross, 2), opex=round(opex, 2),
                               net_profit=round(net, 2), cash_flow=round(net, 2),
                               cumulative_cash=round(cumulative, 2)))

    # yearly summaries
    yearly = []
    for y in range(months // 12):
        chunk = rows[y * 12:(y + 1) * 12]
        yearly.append(YearSummary(
            year=y + 1,
            revenue=round(sum(r.revenue for r in chunk), 2), cogs=round(sum(r.cogs for r in chunk), 2),
            gross_profit=round(sum(r.gross_profit for r in chunk), 2), opex=round(sum(r.opex for r in chunk), 2),
            net_profit=round(sum(r.net_profit for r in chunk), 2),
            ending_customers=chunk[-1].customers, ending_cash=chunk[-1].cumulative_cash))

    # break-even month: first month from which every later month is profitable
    break_even = None
    for i in range(len(rows)):
        if all(r.net_profit > 0 for r in rows[i:]):
            break_even = rows[i].month
            break
    payback = next((r.month for r in rows if r.cumulative_cash >= 0), None)

    contribution = price * (1 - a.cogs_pct / 100) - price * a.marketing_pct_of_revenue / 100
    be_customers = (fixed0 + a.marketing_base_monthly) / contribution if contribution > 0 else None

    funding = _round_up(-min([-startup] + [r.cumulative_cash for r in rows]) * 1.2)

    lifetime = min(1 / (a.monthly_churn_pct / 100), 36) if a.monthly_churn_pct > 0 else 36
    ltv = price * (1 - a.cogs_pct / 100) * lifetime
    cac = a.customer_acquisition_cost
    ratio = ltv / cac if cac > 0 else 0.0

    y3 = yearly[-1] if yearly else None
    gm = (y3.gross_profit / y3.revenue * 100) if y3 and y3.revenue else 0.0
    nm = (y3.net_profit / y3.revenue * 100) if y3 and y3.revenue else 0.0

    score = 0.0
    score += 0 if break_even is None else (40 if break_even <= 12 else 30 if break_even <= 24 else 20)
    score += 25 if nm >= 15 else 15 if nm > 0 else 0
    score += 15 if ratio >= 3 else 8 if ratio >= 1.5 else 0
    # relative to budget is applied by caller (needs budget); keep 0..80 here -> scaled in feasibility()
    plan = FinancialPlan(
        assumptions=a, monthly=rows, yearly=yearly, startup_investment=round(startup, 2),
        monthly_operating_cost=round(rows[0].opex + rows[0].cogs, 2) if rows else 0.0,
        break_even_month=break_even, break_even_customers=round(be_customers, 1) if be_customers else None,
        payback_month=payback, funding_required=funding, ltv=round(ltv, 2), cac=round(cac, 2),
        ltv_cac_ratio=round(ratio, 2), gross_margin_pct=round(gm, 1), net_margin_pct=round(nm, 1),
        feasibility_score=score, notes=list(ESTIMATE_NOTES))
    return plan


def apply_feasibility(plan: FinancialPlan, budget: float) -> FinancialPlan:
    """Add the funding-vs-budget component (max 20 pts) and set the final score/label."""
    pts = 0
    if budget > 0:
        pts = 20 if plan.funding_required <= budget else 10 if plan.funding_required <= 2 * budget else 0
    # base score from project() has a max of 80; add budget fit for a 0-100 score
    plan.feasibility_score = float(min(100, plan.feasibility_score + pts))
    s = plan.feasibility_score
    plan.feasibility_label = "Strong" if s >= 75 else "Moderate" if s >= 55 else "Weak" if s >= 35 else "High risk"
    return plan


def to_dataframe(plan: FinancialPlan) -> pd.DataFrame:
    return pd.DataFrame([r.model_dump() for r in plan.monthly])


def yearly_dataframe(plan: FinancialPlan) -> pd.DataFrame:
    return pd.DataFrame([y.model_dump() for y in plan.yearly])
