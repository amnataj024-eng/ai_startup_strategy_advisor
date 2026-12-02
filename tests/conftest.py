import pytest

from advisor import config
from advisor.models import StartupInput

CANNED = {
    "idea": {"summary": "AI summary", "industry": "EdTech", "idea_score": 82, "uniqueness_score": 7.5,
             "strengths": ["Great team"], "problem_statement": "AI problem"},
    "market": {"overview": "AI overview", "tam": 9e9, "sam": 99e9, "som": 1e6, "growth_rate_pct": "12%", "confidence": "high",
               "data_points": [{"label": "TAM", "value": "$9B", "basis": "verified"}]},
    "competitors": {"competitors": [{"name": "Acme Corp", "type": "direct", "threat_level": "4", "strengths": ["Brand"]}],
                    "positioning": "AI positioning"},
    "business_model": {"model_type": "AI Marketplace", "price_tiers": [{"name": "Basic", "price_monthly": 10}, {"name": "Pro", "price_monthly": 30}],
                       "canvas": {"Key Partners": ["X"]}},
    "financial": {"assumptions": {"price_per_customer_monthly": 40, "monthly_churn_pct": 3, "monthly_growth_pct": 500, "cogs_pct": "20%"}},
    "risk": {"risks": [{"category": "market", "description": "Demand", "probability": 5, "impact": 5, "mitigation": "Validate"},
                       {"category": "weird-category", "description": "Odd", "probability": "2", "impact": 2, "mitigation": "Monitor"}],
             "summary": "AI risk summary"},
    "growth": {"marketing_strategy": "AI marketing"},
    "investor": {"executive_summary": "AI executive summary", "overall_score": 99, "recommendation": "Go!!!"},
}


class FakeLLM:
    """Stand-in for LLMClient: returns canned JSON per agent, can fail on chosen agents."""

    available = True

    def __init__(self, responses=None, fail_on=()):
        self.responses = responses if responses is not None else CANNED
        self.fail_on = set(fail_on)
        self.calls = []

    def complete_json(self, system, user, agent="", **kwargs):
        self.calls.append(agent)
        if agent in self.fail_on:
            raise RuntimeError("simulated LLM outage")
        return dict(self.responses.get(agent, {}))


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch, tmp_path):
    """No real API key and a throw-away database for every test."""
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.db")


@pytest.fixture
def startup():
    return StartupInput(name="EduPath", idea="A mobile app that builds personalised study plans for university students with AI tutoring.",
                        target_market="University students", location="Pakistan", budget_usd=30000, team_size=3)


@pytest.fixture
def fake_llm():
    return FakeLLM()
