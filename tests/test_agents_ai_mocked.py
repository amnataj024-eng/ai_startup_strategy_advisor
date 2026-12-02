"""AI mode tested entirely with mocked LLM responses (no network, no API key)."""
from advisor.graph import AGENT_ORDER, run_analysis
from advisor.agents.investor import compute_scores, recommendation_for
from tests.conftest import CANNED, FakeLLM


def test_ai_mode_calls_every_agent_once(startup, fake_llm):
    s = run_analysis(startup, fake_llm)
    assert s.mode == "ai" and s.is_complete and s.errors == []
    assert sorted(fake_llm.calls) == sorted(AGENT_ORDER)
    assert all("[ai]" in line for line in s.log)


def test_prompts_contain_input_schema_and_prior_context(startup):
    seen = {}

    class Spy(FakeLLM):
        def complete_json(self, system, user, agent="", **kw):
            seen[agent] = (system, user)
            return super().complete_json(system, user, agent, **kw)

    run_analysis(startup, Spy())
    assert "EduPath" in seen["idea"][1] and "JSON schema" in seen["idea"][1]
    assert "never invent statistics" in seen["market"][0].lower()
    assert "IDEA (from earlier agent)" in seen["business_model"][1]       # context passing between agents
    assert "BUSINESS_MODEL (from earlier agent)" in seen["financial"][1]


def test_llm_values_are_used_and_gaps_filled_from_demo(startup, fake_llm):
    s = run_analysis(startup, fake_llm)
    assert s.idea.summary == "AI summary" and s.idea.idea_score == 82 and s.idea.assumptions_to_validate   # filled from demo
    assert s.growth.marketing_strategy == "AI marketing" and len(s.growth.kpis) >= 6                        # filled from demo
    assert s.business_model.model_type == "AI Marketplace" and len(s.business_model.canvas) == 1


def test_market_guardrails_applied_to_llm_output(startup, fake_llm):
    m = run_analysis(startup, fake_llm).market
    assert m.tam >= m.sam >= m.som                                  # SAM 99B > TAM was repaired
    assert m.confidence == "medium"                                 # "high" capped: no live sources
    assert m.data_points[0].basis == "assumption" and "unverified" in m.data_points[0].note
    assert m.growth_rate_pct == 12


def test_competitor_names_flagged_for_verification(startup, fake_llm):
    c = run_analysis(startup, fake_llm).competitors
    assert "verify" in c.competitors[0].name.lower() and c.competitors[0].threat_level == 4


def test_financials_computed_in_python_from_llm_assumptions(startup, fake_llm):
    f = run_analysis(startup, fake_llm).financial
    a = f.assumptions
    assert a.price_per_customer_monthly == 40 and a.monthly_churn_pct == 3 and a.cogs_pct == 20
    assert a.monthly_growth_pct == 30            # 500 clamped
    assert len(f.monthly) == 36 and f.monthly[0].revenue == round(f.monthly[0].customers * 40, 2)


def test_llm_cannot_inject_financial_totals(startup):
    llm = FakeLLM({**CANNED, "financial": {"assumptions": {"price_per_customer_monthly": 40}, "funding_required": 1, "feasibility_score": 100,
                                           "break_even_month": 1}})
    f = run_analysis(startup, llm).financial
    assert f.funding_required != 1 and f.break_even_month != 1


def test_risk_scores_computed_by_code(startup, fake_llm):
    r = run_analysis(startup, fake_llm).risk
    by_desc = {x.description: x for x in r.risks}
    assert by_desc["Demand"].score == 25 and by_desc["Demand"].severity == "Critical"
    assert by_desc["Odd"].category == "operational" and by_desc["Odd"].probability == 2
    assert r.risks[0].id == "R1" and r.summary == "AI risk summary" and r.overall_score > 0


def test_investor_numbers_cannot_be_overridden_by_llm(startup, fake_llm):
    s = run_analysis(startup, fake_llm)
    overall, _ = compute_scores(s)
    assert s.investor.executive_summary == "AI executive summary"
    assert s.investor.overall_score == overall != 99
    assert s.investor.recommendation == recommendation_for(overall)


def test_single_agent_failure_falls_back_and_is_reported(startup):
    llm = FakeLLM(fail_on={"market"})
    s = run_analysis(startup, llm)
    assert s.is_complete and s.mode == "ai"
    assert any("Market Research Agent" in e and "fallback" in e for e in s.errors)
    assert any("Market Research Agent completed [demo]" in l for l in s.log)
    assert any("Startup Idea Analysis Agent completed [ai]" in l for l in s.log)
    assert s.market.tam >= s.market.sam >= s.market.som > 0


def test_total_llm_outage_still_produces_full_report(startup):
    s = run_analysis(startup, FakeLLM(fail_on=set(AGENT_ORDER)))
    assert s.is_complete and len(s.errors) == 8 and all("[demo]" in l for l in s.log)


def test_invalid_llm_output_is_rejected_and_falls_back(startup):
    llm = FakeLLM({**CANNED, "idea": {"idea_score": "not-a-number"}, "risk": {"risks": "garbage"}})
    s = run_analysis(startup, llm)
    assert s.is_complete
    assert any("Startup Idea Analysis Agent" in e for e in s.errors)
    assert 0 < s.idea.idea_score <= 95 and s.risk.risks


def test_empty_llm_responses_equal_demo_output(startup):
    ai = run_analysis(startup, FakeLLM({}))
    demo = run_analysis(startup)
    assert ai.idea.model_dump() == demo.idea.model_dump()
    assert ai.financial.model_dump() == demo.financial.model_dump()
    assert ai.investor.overall_score == demo.investor.overall_score


def test_unavailable_client_means_demo_mode(startup):
    class NoKey(FakeLLM):
        available = False

    s = run_analysis(startup, NoKey())
    assert s.mode == "demo" and s.errors == []
