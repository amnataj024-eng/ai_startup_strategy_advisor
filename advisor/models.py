"""Pydantic models: startup input, every agent's structured output, and the shared graph state."""
import operator
from datetime import datetime
from typing import Annotated, Optional

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator


# --------------------------------------------------------------------------- #
# Lenient coercion helpers (LLM output is messy: strings for numbers, dicts in lists...)
# --------------------------------------------------------------------------- #
def _num(lo, hi, as_int=False, default=0.0):
    def convert(v):
        if v is None or v == "":
            return int(default) if as_int else float(default)
        try:
            x = float(str(v).replace(",", "").replace("$", "").replace("%", "").strip())
        except (TypeError, ValueError):
            raise ValueError("not a number")
        x = max(lo, min(hi, x))
        return int(round(x)) if as_int else x

    return BeforeValidator(convert)


def _text(v):
    if v is None:
        return ""
    if isinstance(v, (list, tuple)):
        return "; ".join(_text(i) for i in v)
    if isinstance(v, dict):
        return "; ".join(f"{k}: {_text(x)}" for k, x in v.items())
    return str(v)


def _strlist(v):
    if v is None or v == "":
        return []
    if isinstance(v, (str, dict)):
        v = [v]
    return [_text(i) for i in v if i not in (None, "")]


def _choice(options, default):
    def convert(v):
        s = str(v or "").strip().lower()
        for o in options:
            if s == o or s.startswith(o):
                return o
        return default

    return BeforeValidator(convert)


Text = Annotated[str, BeforeValidator(_text)]
StrList = Annotated[list[str], BeforeValidator(_strlist)]
Score100 = Annotated[float, _num(0, 100)]
Score10 = Annotated[float, _num(0, 10)]
Pct = Annotated[float, _num(0, 100)]
Money = Annotated[float, _num(0, 1e15)]
Level5 = Annotated[int, _num(1, 5, as_int=True, default=3)]
Growth = Annotated[float, _num(-100, 1000)]


class _Base(BaseModel):
    model_config = ConfigDict(extra="ignore", populate_by_name=True)


# --------------------------------------------------------------------------- #
# Input
# --------------------------------------------------------------------------- #
class StartupInput(_Base):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=120)
    idea: str = Field(min_length=10, max_length=4000)
    target_market: str = ""
    location: str = "Global"
    budget_usd: float = Field(50000, ge=0)
    team_size: int = Field(2, ge=1, le=500)
    stage: str = "Idea"


# --------------------------------------------------------------------------- #
# Agent 1 - Idea analysis
# --------------------------------------------------------------------------- #
class IdeaAnalysis(_Base):
    summary: Text = ""
    problem_statement: Text = ""
    proposed_solution: Text = ""
    target_customer_profile: Text = ""
    industry: Text = ""
    uniqueness_score: Score10 = 0
    idea_score: Score100 = 0
    assumptions_to_validate: StrList = Field(default_factory=list)
    strengths: StrList = Field(default_factory=list)
    concerns: StrList = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Agent 2 - Market research
# --------------------------------------------------------------------------- #
class MarketDataPoint(_Base):
    label: Text = ""
    value: Text = ""
    basis: Annotated[str, _choice(["verified", "assumption", "illustrative"], "assumption")] = "illustrative"
    note: Text = ""


class MarketResearch(_Base):
    overview: Text = ""
    tam: Money = 0
    sam: Money = 0
    som: Money = 0
    growth_rate_pct: Growth = 0
    demand_analysis: Text = ""
    trends: StrList = Field(default_factory=list)
    opportunities: StrList = Field(default_factory=list)
    research_gaps: StrList = Field(default_factory=list)
    confidence: Annotated[str, _choice(["low", "medium", "high"], "low")] = "low"
    data_points: list[MarketDataPoint] = Field(default_factory=list)
    disclaimer: Text = (
        "Market figures are illustrative estimates/assumptions, not verified research data. "
        "Validate them with primary research and trusted third-party sources before relying on them."
    )


# --------------------------------------------------------------------------- #
# Agent 3 - Competitors
# --------------------------------------------------------------------------- #
class Competitor(_Base):
    name: Text = ""
    type: Annotated[str, _choice(["direct", "indirect"], "direct")] = "direct"
    strengths: StrList = Field(default_factory=list)
    weaknesses: StrList = Field(default_factory=list)
    pricing: Text = ""
    positioning: Text = ""
    threat_level: Level5 = 3


class SWOT(_Base):
    strengths: StrList = Field(default_factory=list)
    weaknesses: StrList = Field(default_factory=list)
    opportunities: StrList = Field(default_factory=list)
    threats: StrList = Field(default_factory=list)


class CompetitorAnalysis(_Base):
    competitors: list[Competitor] = Field(default_factory=list)
    positioning: Text = ""
    differentiation_strategy: Text = ""
    competitive_advantages: StrList = Field(default_factory=list)
    swot: SWOT = Field(default_factory=SWOT)


# --------------------------------------------------------------------------- #
# Agent 4 - Business model
# --------------------------------------------------------------------------- #
class RevenueStream(_Base):
    name: Text = ""
    description: Text = ""
    share_pct: Pct = 0


class PriceTier(_Base):
    name: Text = ""
    price_monthly: Money = 0
    features: StrList = Field(default_factory=list)


class BusinessModelPlan(_Base):
    model_type: Text = ""
    revenue_streams: list[RevenueStream] = Field(default_factory=list)
    pricing_strategy: Text = ""
    price_tiers: list[PriceTier] = Field(default_factory=list)
    customer_segments: StrList = Field(default_factory=list)
    acquisition_channels: StrList = Field(default_factory=list)
    retention_strategy: Text = ""
    monetization_methods: StrList = Field(default_factory=list)
    key_partnerships: StrList = Field(default_factory=list)
    cost_structure: StrList = Field(default_factory=list)
    canvas: dict[str, StrList] = Field(default_factory=dict)


# --------------------------------------------------------------------------- #
# Agent 5 - Financial planning (numbers computed in Python, never by the LLM)
# --------------------------------------------------------------------------- #
class FinancialAssumptions(_Base):
    price_per_customer_monthly: Money = 29
    initial_customers: Money = 20
    base_new_customers_monthly: Money = 20
    monthly_growth_pct: Annotated[float, _num(-10, 30)] = 4
    monthly_churn_pct: Annotated[float, _num(0, 50)] = 4
    cogs_pct: Annotated[float, _num(0, 95)] = 25
    marketing_pct_of_revenue: Annotated[float, _num(0, 60)] = 15
    marketing_base_monthly: Money = 500
    tax_rate_pct: Annotated[float, _num(0, 50)] = 20
    fixed_cost_growth_yearly_pct: Annotated[float, _num(0, 100)] = 10
    customer_acquisition_cost: Money = 45
    startup_costs: dict[str, Money] = Field(default_factory=dict)
    monthly_fixed_costs: dict[str, Money] = Field(default_factory=dict)


class MonthlyRow(_Base):
    month: int
    customers: float
    revenue: float
    cogs: float
    gross_profit: float
    opex: float
    net_profit: float
    cash_flow: float
    cumulative_cash: float


class YearSummary(_Base):
    year: int
    revenue: float
    cogs: float
    gross_profit: float
    opex: float
    net_profit: float
    ending_customers: float
    ending_cash: float


class FinancialPlan(_Base):
    assumptions: FinancialAssumptions = Field(default_factory=FinancialAssumptions)
    monthly: list[MonthlyRow] = Field(default_factory=list)
    yearly: list[YearSummary] = Field(default_factory=list)
    startup_investment: float = 0
    monthly_operating_cost: float = 0
    break_even_month: Optional[int] = None
    break_even_customers: Optional[float] = None
    payback_month: Optional[int] = None
    funding_required: float = 0
    ltv: float = 0
    cac: float = 0
    ltv_cac_ratio: float = 0
    gross_margin_pct: float = 0
    net_margin_pct: float = 0
    feasibility_score: float = 0
    feasibility_label: str = ""
    notes: list[str] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Agent 6 - Risk
# --------------------------------------------------------------------------- #
RISK_CATEGORIES = ["market", "financial", "operational", "technical", "legal"]


def severity_for(score: int) -> str:
    if score >= 15:
        return "Critical"
    if score >= 10:
        return "High"
    if score >= 5:
        return "Medium"
    return "Low"


class Risk(_Base):
    id: Text = ""
    category: Annotated[str, _choice(RISK_CATEGORIES, "operational")] = "operational"
    description: Text = ""
    probability: Level5 = 3
    impact: Level5 = 3
    score: int = 0
    severity: str = "Medium"
    mitigation: Text = ""

    @model_validator(mode="after")
    def _compute(self):
        self.score = int(self.probability) * int(self.impact)
        self.severity = severity_for(self.score)
        return self


class RiskAssessment(_Base):
    risks: list[Risk] = Field(default_factory=list)
    overall_score: Score100 = 0
    overall_level: Text = ""
    summary: Text = ""


# --------------------------------------------------------------------------- #
# Agent 7 - Growth & execution
# --------------------------------------------------------------------------- #
class Phase(_Base):
    phase: Text = ""
    timeframe: Text = ""
    goals: StrList = Field(default_factory=list)


class WeeklyPlan(_Base):
    period: Text = ""
    focus: Text = ""
    actions: StrList = Field(default_factory=list)


class Milestone(_Base):
    timeframe: Text = ""
    milestone: Text = ""
    success_metric: Text = ""


class Channel(_Base):
    name: Text = ""
    priority: Text = "Medium"
    budget_pct: Pct = 0
    tactic: Text = ""


class KPI(_Base):
    name: Text = ""
    target: Text = ""
    frequency: Text = ""
    description: Text = ""


class GrowthStrategy(_Base):
    launch_roadmap: list[Phase] = Field(default_factory=list)
    plan_30_days: list[WeeklyPlan] = Field(default_factory=list)
    roadmap_90_days: list[Milestone] = Field(default_factory=list)
    marketing_channels: list[Channel] = Field(default_factory=list)
    marketing_strategy: Text = ""
    acquisition_plan: StrList = Field(default_factory=list)
    growth_strategy: Text = ""
    scaling_strategy: StrList = Field(default_factory=list)
    kpis: list[KPI] = Field(default_factory=list)
    execution_milestones: list[Milestone] = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Agent 8 - Investor report
# --------------------------------------------------------------------------- #
class InvestorReport(_Base):
    executive_summary: Text = ""
    investment_thesis: Text = ""
    highlights: StrList = Field(default_factory=list)
    key_risks: StrList = Field(default_factory=list)
    traction_milestones: StrList = Field(default_factory=list)
    funding_ask: Money = 0
    use_of_funds: dict[str, Pct] = Field(default_factory=dict)
    overall_score: Score100 = 0
    score_breakdown: dict[str, Score100] = Field(default_factory=dict)
    recommendation: Text = ""
    verdict: Text = ""
    next_steps: StrList = Field(default_factory=list)
    pitch_outline: StrList = Field(default_factory=list)


# --------------------------------------------------------------------------- #
# Shared LangGraph state
# --------------------------------------------------------------------------- #
class AdvisorState(BaseModel):
    """State flowing through the LangGraph workflow. `log`/`errors` use reducers so
    parallel branches can append safely."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    startup: StartupInput
    mode: str = "demo"  # "demo" or "ai"
    created_at: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M"))
    idea: Optional[IdeaAnalysis] = None
    market: Optional[MarketResearch] = None
    competitors: Optional[CompetitorAnalysis] = None
    business_model: Optional[BusinessModelPlan] = None
    financial: Optional[FinancialPlan] = None
    risk: Optional[RiskAssessment] = None
    growth: Optional[GrowthStrategy] = None
    investor: Optional[InvestorReport] = None
    log: Annotated[list[str], operator.add] = Field(default_factory=list)
    errors: Annotated[list[str], operator.add] = Field(default_factory=list)

    @property
    def is_complete(self) -> bool:
        return all(getattr(self, k) is not None for k in
                   ("idea", "market", "competitors", "business_model", "financial", "risk", "growth", "investor"))
