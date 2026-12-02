import pytest

from advisor import finance
from advisor.knowledge import GENERAL, INDUSTRIES
from advisor.models import FinancialAssumptions


def assumptions(**kw):
    base = dict(price_per_customer_monthly=50, initial_customers=10, base_new_customers_monthly=10, monthly_growth_pct=3,
                monthly_churn_pct=3, cogs_pct=20, marketing_pct_of_revenue=10, marketing_base_monthly=200, tax_rate_pct=20,
                fixed_cost_growth_yearly_pct=5, customer_acquisition_cost=40,
                startup_costs={"mvp": 10000}, monthly_fixed_costs={"salaries": 3000})
    base.update(kw)
    return FinancialAssumptions(**base)


def test_projection_shape_and_totals():
    plan = finance.project(assumptions())
    assert len(plan.monthly) == 36 and len(plan.yearly) == 3
    assert plan.startup_investment == 10000
    assert plan.yearly[0].revenue == pytest.approx(sum(r.revenue for r in plan.monthly[:12]), rel=1e-6)
    assert plan.monthly[-1].cumulative_cash == pytest.approx(plan.yearly[-1].ending_cash)


def test_month_one_formula():
    a = assumptions(initial_customers=0, base_new_customers_monthly=100, monthly_churn_pct=0)
    r = finance.project(a).monthly[0]
    assert r.customers == 100 and r.revenue == 5000 and r.cogs == 1000 and r.gross_profit == 4000
    assert r.opex == pytest.approx(3000 + 200 + 500)  # fixed + marketing base + 10% of revenue


def test_break_even_detected_when_profitable():
    plan = finance.project(assumptions(price_per_customer_monthly=500, startup_costs={}, monthly_fixed_costs={"x": 100}))
    assert plan.break_even_month == 1 and plan.funding_required == 0 and plan.payback_month == 1


def test_no_break_even_when_unprofitable():
    plan = finance.project(assumptions(price_per_customer_monthly=1, monthly_fixed_costs={"x": 50000}))
    assert plan.break_even_month is None and plan.funding_required > 0 and plan.payback_month is None


def test_funding_includes_buffer_and_rounding():
    plan = finance.project(assumptions(price_per_customer_monthly=1))
    deficit = -min([-plan.startup_investment] + [r.cumulative_cash for r in plan.monthly])
    assert plan.funding_required >= deficit * 1.2 and plan.funding_required % 1000 == 0


def test_unit_economics():
    plan = finance.project(assumptions(monthly_churn_pct=4, cogs_pct=20, price_per_customer_monthly=50, customer_acquisition_cost=40))
    assert plan.ltv == pytest.approx(50 * 0.8 * 25) and plan.ltv_cac_ratio == pytest.approx(plan.ltv / 40, rel=1e-2)
    assert plan.break_even_customers == pytest.approx((3000 + 200) / (50 * 0.8 - 50 * 0.10), rel=1e-2)


def test_zero_churn_caps_lifetime():
    assert finance.project(assumptions(monthly_churn_pct=0)).ltv == pytest.approx(50 * 0.8 * 36)


def test_tax_only_on_profit():
    loss = finance.project(assumptions(price_per_customer_monthly=1)).monthly[0]
    assert loss.net_profit < 0 and loss.net_profit == pytest.approx(loss.gross_profit - loss.opex)


def test_feasibility_score_bounds_and_label():
    for prof in list(INDUSTRIES.values()) + [GENERAL]:
        a = finance.default_assumptions(prof, 50000, 3)
        plan = finance.apply_feasibility(finance.project(a), 50000)
        assert 0 <= plan.feasibility_score <= 100
        assert plan.feasibility_label in {"Strong", "Moderate", "Weak", "High risk"}


def test_budget_fit_adds_points():
    p = finance.project(assumptions())
    base = p.feasibility_score
    assert finance.apply_feasibility(p.model_copy(), 10**9).feasibility_score == min(100, base + 20)
    assert finance.apply_feasibility(p.model_copy(), 0).feasibility_score == base


def test_sanitize_clamps_extremes():
    a = finance.sanitize(FinancialAssumptions(price_per_customer_monthly=0, initial_customers=10**9, startup_costs={"a": 5}))
    assert a.price_per_customer_monthly >= 0.5 and a.initial_customers <= 100000


def test_dataframes():
    plan = finance.project(assumptions())
    assert len(finance.to_dataframe(plan)) == 36 and list(finance.yearly_dataframe(plan)["year"]) == [1, 2, 3]


def test_deterministic():
    assert finance.project(assumptions()).model_dump() == finance.project(assumptions()).model_dump()
