from .business_model import BusinessModelAgent
from .competitor import CompetitorAgent
from .financial import FinancialAgent
from .growth import GrowthAgent
from .idea import IdeaAgent
from .investor import InvestorAgent
from .market import MarketAgent
from .risk import RiskAgent

AGENT_CLASSES = [IdeaAgent, MarketAgent, CompetitorAgent, BusinessModelAgent,
                 FinancialAgent, RiskAgent, GrowthAgent, InvestorAgent]


def build_agents(llm=None) -> dict:
    """Instantiate all 8 agents keyed by their state key."""
    return {cls.key: cls(llm) for cls in AGENT_CLASSES}
