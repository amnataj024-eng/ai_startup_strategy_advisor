from ..finance import apply_feasibility, default_assumptions, project, sanitize
from ..knowledge import detect_industry
from ..models import FinancialAssumptions, FinancialPlan
from .base import BaseAgent
from .business_model import blended_price


class FinancialAgent(BaseAgent):
    key = "financial"
    title = "Financial Planning Agent"
    role = ("You propose financial ASSUMPTIONS only. Python code computes all totals, projections and break-even; "
            "do not calculate them yourself.")
    task = ("Propose realistic assumptions for a lean startup: price_per_customer_monthly, initial_customers, base_new_customers_monthly, "
            "monthly_growth_pct, monthly_churn_pct, cogs_pct, marketing_pct_of_revenue, marketing_base_monthly, tax_rate_pct, "
            "fixed_cost_growth_yearly_pct, customer_acquisition_cost, startup_costs (dict name->USD) and monthly_fixed_costs (dict name->USD).")
    output_model = FinancialPlan
    schema_model = FinancialAssumptions

    def _plan(self, a, state):
        return apply_feasibility(project(a), state.startup.budget_usd)

    def demo(self, state):
        s = state.startup
        _, prof = detect_industry(f"{s.idea} {s.target_market}")
        price = blended_price(state.business_model.price_tiers) if state.business_model else None
        a = default_assumptions(prof, s.budget_usd, s.team_size, price)
        return self._plan(a, state)

    def parse_llm(self, data, base, state):
        raw = data.get("assumptions", data) if isinstance(data, dict) else {}
        merged = base.assumptions.model_dump()
        for k, v in (raw or {}).items():
            if k in merged and v not in (None, "", {}, []):
                merged[k] = v
        return self._plan(sanitize(FinancialAssumptions.model_validate(merged)), state)
