import pytest
from pydantic import ValidationError

from advisor.models import (AdvisorState, FinancialAssumptions, IdeaAnalysis, MarketResearch, Risk, StartupInput, severity_for)


def test_startup_input_valid_and_stripped():
    s = StartupInput(name="  Acme  ", idea="  A sufficiently long idea text.  ")
    assert s.name == "Acme" and s.location == "Global" and s.team_size == 2


@pytest.mark.parametrize("kwargs", [
    dict(name="", idea="long enough idea text"), dict(name="X", idea="short"),
    dict(name="X", idea="long enough idea text", budget_usd=-5), dict(name="X", idea="long enough idea text", team_size=0)])
def test_startup_input_rejects_bad_values(kwargs):
    with pytest.raises(ValidationError):
        StartupInput(**kwargs)


def test_scores_are_clamped_and_coerced():
    i = IdeaAnalysis(idea_score="150", uniqueness_score=-3)
    assert i.idea_score == 100 and i.uniqueness_score == 0


def test_text_and_list_coercion():
    i = IdeaAnalysis(summary=["a", "b"], strengths=[{"k": "v"}, "plain", None], concerns="single")
    assert i.summary == "a; b" and i.strengths == ["k: v", "plain"] and i.concerns == ["single"]


def test_market_basis_and_confidence_normalised():
    m = MarketResearch(confidence="HIGH confidence", data_points=[{"label": "x", "basis": "made up"}])
    assert m.confidence == "high" and m.data_points[0].basis == "assumption"
    assert MarketResearch(confidence="???").confidence == "low"


@pytest.mark.parametrize("p,i,score,sev", [(5, 5, 25, "Critical"), (3, 4, 12, "High"), (2, 3, 6, "Medium"), (1, 2, 2, "Low")])
def test_risk_score_and_severity_are_computed(p, i, score, sev):
    r = Risk(probability=p, impact=i, score=999, severity="bogus")
    assert (r.score, r.severity) == (score, sev)


def test_risk_levels_clamped_and_category_default():
    r = Risk(probability="9", impact=0, category="nonsense")
    assert (r.probability, r.impact, r.category) == (5, 1, "operational")


def test_severity_boundaries():
    assert [severity_for(x) for x in (4, 5, 9, 10, 14, 15)] == ["Low", "Medium", "Medium", "High", "High", "Critical"]


def test_financial_assumptions_clamp():
    a = FinancialAssumptions(monthly_churn_pct=900, cogs_pct="150%", monthly_growth_pct=-50)
    assert a.monthly_churn_pct == 50 and a.cogs_pct == 95 and a.monthly_growth_pct == -10


def test_non_numeric_text_in_number_field_fails():
    with pytest.raises(ValidationError):
        IdeaAnalysis(idea_score="abc")


def test_state_starts_incomplete_and_roundtrips(startup):
    s = AdvisorState(startup=startup)
    assert not s.is_complete and s.log == [] and s.mode == "demo"
    assert AdvisorState.model_validate_json(s.model_dump_json()).startup.name == "EduPath"
