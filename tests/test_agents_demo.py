import pytest

from advisor.agents import AGENT_CLASSES, build_agents
from advisor.agents.business_model import blended_price
from advisor.agents.investor import compute_scores, recommendation_for
from advisor.graph import run_analysis
from advisor.knowledge import INDUSTRIES
from advisor.models import StartupInput


@pytest.fixture
def state(startup):
    return run_analysis(startup)


def test_eight_agents_exist():
    assert len(AGENT_CLASSES) == 8 and list(build_agents()) == [
        "idea", "market", "competitors", "business_model", "financial", "risk", "growth", "investor"]


def test_demo_runs_without_key_and_is_complete(state):
    assert state.mode == "demo" and state.is_complete and state.errors == []
    assert all("[demo]" in line for line in state.log)


def test_idea_agent(state):
    i = state.idea
    assert i.industry.startswith("Education") and 0 < i.idea_score <= 95 and 1 <= i.uniqueness_score <= 10
    assert i.problem_statement and i.proposed_solution and i.target_customer_profile == "University students"
    assert len(i.assumptions_to_validate) >= 4


def test_better_described_idea_scores_higher():
    vague = run_analysis(StartupInput(name="V", idea="An app that does things for people."))
    rich = run_analysis(StartupInput(
        name="R", idea="An AI platform that automates manual tutoring workflows for students who struggle with expensive, slow exam preparation, "
                       "using personalised data-driven study plans on mobile.", target_market="University students", location="Pakistan"))
    assert rich.idea.idea_score > vague.idea.idea_score


def test_market_agent_orders_and_labels(state):
    m = state.market
    assert m.tam >= m.sam >= m.som > 0 and m.confidence == "low"
    assert all(d.basis in {"assumption", "illustrative"} for d in m.data_points)   # nothing is claimed as verified
    assert "not verified" in m.disclaimer.lower() and m.research_gaps


def test_global_scope_is_larger_than_regional(startup):
    glob = run_analysis(startup.model_copy(update={"location": "Global"}))
    local = run_analysis(startup)
    assert glob.market.tam > local.market.tam


def test_competitors(state):
    c = state.competitors
    assert {x.type for x in c.competitors} == {"direct", "indirect"}
    assert all(1 <= x.threat_level <= 5 for x in c.competitors)
    assert c.swot.strengths and c.swot.weaknesses and c.swot.opportunities and c.swot.threats
    assert c.differentiation_strategy and c.competitive_advantages


def test_business_model(state):
    b = state.business_model
    assert sum(r.share_pct for r in b.revenue_streams) == 100 and len(b.price_tiers) == 3
    assert b.price_tiers[0].price_monthly < b.price_tiers[1].price_monthly < b.price_tiers[2].price_monthly
    assert set(b.canvas) == {"Key Partners", "Key Activities", "Key Resources", "Value Propositions", "Customer Relationships",
                             "Channels", "Customer Segments", "Cost Structure", "Revenue Streams"}


def test_financial_uses_business_model_price(state):
    assert state.financial.assumptions.price_per_customer_monthly == pytest.approx(blended_price(state.business_model.price_tiers))
    assert len(state.financial.monthly) == 36 and state.financial.notes


def test_blended_price_edge_cases():
    assert blended_price([]) == 0.0


def test_risk_agent(state):
    r = state.risk
    cats = {x.category for x in r.risks}
    assert cats == {"market", "financial", "operational", "technical", "legal"}
    assert [x.score for x in r.risks] == sorted([x.score for x in r.risks], reverse=True)
    assert [x.id for x in r.risks] == [f"R{n}" for n in range(1, len(r.risks) + 1)]
    assert 0 <= r.overall_score <= 100 and r.overall_level in {"Low", "Moderate", "High"} and all(x.mitigation for x in r.risks)


def test_regulated_industry_has_higher_legal_risk():
    legal = lambda s: max(x.score for x in s.risks if x.category == "legal") if False else [x for x in s.risks if "Non-compliance" in x.description][0].score
    fin = run_analysis(StartupInput(name="P", idea="A digital wallet and payment app for remittance and bank loans."))
    gen = run_analysis(StartupInput(name="G", idea="A simple directory website listing local things nearby."))
    assert legal(fin.risk) > legal(gen.risk)


def test_growth_agent(state):
    g = state.growth
    assert len(g.plan_30_days) == 4 and len(g.roadmap_90_days) == 3 and len(g.kpis) >= 6
    assert abs(sum(c.budget_pct for c in g.marketing_channels) - 100) < 1e-6 and g.scaling_strategy and g.execution_milestones


def test_b2b_and_b2c_use_different_channels():
    b2b = run_analysis(StartupInput(name="B", idea="A SaaS dashboard and workflow automation tool for enterprise teams."))
    b2c = run_analysis(StartupInput(name="C", idea="A mobile app helping students learn languages at home."))
    assert b2b.growth.marketing_channels[0].name != b2c.growth.marketing_channels[0].name


def test_investor_agent_is_consistent(state):
    v = state.investor
    overall, parts = compute_scores(state)
    assert v.overall_score == overall and v.score_breakdown == parts and len(parts) == 5
    assert v.recommendation == recommendation_for(overall)
    assert v.funding_ask % 5000 == 0 and sum(v.use_of_funds.values()) == 100
    assert v.executive_summary and v.pitch_outline and v.next_steps


@pytest.mark.parametrize("score,rec", [(85, "Go"), (70, "Go"), (60, "Go with conditions"), (45, "Refine or pivot before investing"), (10, "No-go for now")])
def test_recommendation_thresholds(score, rec):
    assert recommendation_for(score) == rec


def test_every_industry_profile_runs():
    for key, prof in INDUSTRIES.items():
        kw = prof["keywords"][0]
        s = run_analysis(StartupInput(name=key, idea=f"A new {kw} solution that helps customers save time and money every day."))
        assert s.is_complete and s.idea.industry == prof["name"]
