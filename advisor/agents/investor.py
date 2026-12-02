from ..models import InvestorReport
from .base import BaseAgent

WEIGHTS = {"Idea quality": 0.25, "Market potential": 0.20, "Financial feasibility": 0.25, "Risk profile": 0.20, "Competitive position": 0.10}


def compute_scores(state) -> tuple[float, dict]:
    """Weighted composite score; every component is computed in Python from the other agents' outputs."""
    idea = state.idea.idea_score if state.idea else 50
    if state.market:
        factor = {"low": 0.9, "medium": 1.0, "high": 1.0}.get(state.market.confidence, 0.9)
        market = min(100.0, (35 + state.market.growth_rate_pct * 2.5) * factor)
    else:
        market = 50
    fin = state.financial.feasibility_score if state.financial else 40
    risk = 100 - (state.risk.overall_score if state.risk else 50)
    comp = 60.0
    if state.competitors and state.competitors.competitors:
        threats = [c.threat_level for c in state.competitors.competitors]
        comp = max(0.0, 100 - sum(threats) / len(threats) * 15)
    parts = {"Idea quality": idea, "Market potential": market, "Financial feasibility": fin,
             "Risk profile": risk, "Competitive position": comp}
    parts = {k: round(float(v), 1) for k, v in parts.items()}
    return round(sum(parts[k] * w for k, w in WEIGHTS.items()), 1), parts


def recommendation_for(score: float) -> str:
    return ("Go" if score >= 70 else "Go with conditions" if score >= 55
            else "Refine or pivot before investing" if score >= 40 else "No-go for now")


class InvestorAgent(BaseAgent):
    key = "investor"
    title = "Investor Report Agent"
    role = "You compile the other agents' findings into a concise, honest, investor-ready narrative."
    task = ("Write executive_summary, investment_thesis, highlights, key_risks, traction_milestones, verdict, next_steps and pitch_outline. "
            "Numeric scores, funding ask and use of funds are computed by code; be honest about uncertainty and mark estimates.")
    output_model = InvestorReport

    def demo(self, state):
        s, fin, mk, rk = state.startup, state.financial, state.market, state.risk
        overall, parts = compute_scores(state)
        rec = recommendation_for(overall)
        ask = fin.funding_required if fin else 0.0
        be = f"month {fin.break_even_month}" if fin and fin.break_even_month else "beyond month 36 (under current assumptions)"
        return InvestorReport(
            executive_summary=(
                f"{s.name} is a {state.idea.industry if state.idea else 'technology'} startup at the {s.stage.lower()} stage. "
                f"{state.idea.summary if state.idea else s.idea} "
                f"The analysis (based on illustrative estimates and stated assumptions) gives an overall score of {overall:.0f}/100 "
                f"with the recommendation: {rec}. Estimated funding need is about ${ask:,.0f}; projected break-even is {be}."),
            investment_thesis=(
                f"Focused entry into a growing market ({mk.growth_rate_pct:.0f}% assumed annual growth), a clear niche "
                f"({s.target_market.strip() or 'to be refined'}), and a recurring-revenue model with estimated LTV:CAC of "
                f"{fin.ltv_cac_ratio:.1f}. Returns depend on validating demand and controlling acquisition cost."
                if fin and mk else "Thesis requires completed market and financial analysis."),
            highlights=[
                f"Idea score {state.idea.idea_score:.0f}/100, uniqueness {state.idea.uniqueness_score:.1f}/10" if state.idea else "Idea analysed",
                f"Business model: {state.business_model.model_type}" if state.business_model else "Business model defined",
                f"Estimated gross margin (year 3): {fin.gross_margin_pct:.0f}%" if fin else "Margins estimated",
                f"Estimated LTV:CAC {fin.ltv_cac_ratio:.1f}" if fin else "Unit economics estimated",
            ],
            key_risks=[f"{r.description} ({r.severity})" for r in (rk.risks[:4] if rk else [])],
            traction_milestones=[m.milestone + " - " + m.success_metric for m in (state.growth.execution_milestones if state.growth else [])],
            verdict=(f"{rec}. Treat all financial and market figures as estimates; validate demand with real customers before committing capital."),
            next_steps=["Run customer interviews and a pre-sale test", "Build the MVP with the lean scope defined in the roadmap",
                        "Refine pricing using early customer feedback", "Prepare a pitch deck and approach angel/seed investors once traction appears"],
            pitch_outline=["Problem", "Solution", "Market opportunity (with assumptions)", "Product and business model", "Competition and differentiation",
                           "Traction and roadmap", "Financial projections", "Team", "Funding ask and use of funds"])

    def postprocess(self, out, state):
        overall, parts = compute_scores(state)
        ask = state.financial.funding_required if state.financial else 0.0
        out.overall_score, out.score_breakdown = overall, parts
        out.recommendation = recommendation_for(overall)
        out.funding_ask = float(round(ask / 5000.0) * 5000.0) if ask else 0.0
        out.use_of_funds = {"Product development": 40.0, "Marketing and sales": 25.0, "Operations and team": 20.0,
                            "Legal and compliance": 5.0, "Runway buffer": 10.0}
        return out
