from ..knowledge import detect_industry, hits, words
from ..models import Risk, RiskAssessment
from .base import BaseAgent


def overall_from(risks: list) -> tuple[float, str]:
    """Overall risk 0-100 = mean(probability x impact) / 25."""
    if not risks:
        return 0.0, "Unknown"
    score = round(sum(r.score for r in risks) / len(risks) / 25 * 100, 1)
    return score, ("High" if score >= 55 else "Moderate" if score >= 35 else "Low")


class RiskAgent(BaseAgent):
    key = "risk"
    title = "Risk Assessment Agent"
    role = "You build a risk register across market, financial, operational, technical and legal risks."
    task = ("List 8-12 risks. Each has category (market/financial/operational/technical/legal), description, probability 1-5, "
            "impact 1-5 and mitigation. Add a short summary. Scores/severity are computed by code.")
    output_model = RiskAssessment

    def demo(self, state):
        s = state.startup
        _, prof = detect_industry(f"{s.idea} {s.target_market}")
        idea_score = state.idea.idea_score if state.idea else 50
        threats = [c.threat_level for c in state.competitors.competitors] if state.competitors else [3]
        avg_threat = sum(threats) / len(threats)
        fin = state.financial
        funding = fin.funding_required if fin else 0
        ratio = funding / s.budget_usd if s.budget_usd > 0 else 3
        ai_like = hits(words(s.idea), ["ai", "machine", "predict", "automat", "data"]) > 0
        r = [
            ("market", "Customer demand is weaker than assumed; users keep their current alternatives.",
             4 if idea_score < 55 else 3, 5, "Run 15-20 customer interviews and a landing-page test before building; pre-sell to early adopters."),
            ("market", "Incumbents or funded challengers copy features or compete on price.",
             4 if avg_threat >= 3.5 else 3, 4, "Focus on a niche, build community and switching value, and compete on service rather than price."),
            ("financial", "Cash runs out before the business breaks even.",
             5 if ratio > 2 else 4 if ratio > 1 else 2, 5, "Keep a lean MVP, stage spending against milestones, and start funding conversations 6 months before runway ends."),
            ("financial", "Customer acquisition cost is higher than planned.",
             3, 4, "Test channels with small budgets, track CAC weekly and double down only on channels with LTV:CAC above 3."),
            ("operational", "Key-person dependence and limited team bandwidth.",
             4 if s.team_size <= 2 else 3, 4, "Document processes, share responsibilities, and recruit advisors or part-time specialists."),
            ("operational", "Customer support and delivery quality degrade as customers grow.",
             3, 3, "Build self-service help content early and automate repetitive support tasks."),
            ("technical", "MVP is delayed or fails to meet quality and scalability expectations.",
             4 if ai_like else 3, 4, "Scope a minimal MVP, use proven managed services, and ship in short iterations."),
            ("technical", "Data breach, downtime or loss of customer data.",
             2, 5, "Use managed cloud services, encryption, backups, access control and an incident-response checklist."),
            ("legal", f"Non-compliance with {prof['reg_note']}.",
             4 if prof["regulated"] else 2, 5 if prof["regulated"] else 3, "Get early legal advice, document compliance, and design privacy-by-default."),
            ("legal", "Intellectual-property, trademark or contract disputes.",
             2, 3, "Run trademark searches, use clear founder/contractor IP agreements and standard customer terms."),
        ]
        risks = [Risk(category=c, description=d, probability=p, impact=i, mitigation=m) for c, d, p, i, m in r]
        return RiskAssessment(risks=risks, summary="")

    def postprocess(self, out, state):
        out.risks.sort(key=lambda x: x.score, reverse=True)
        for n, rk in enumerate(out.risks, 1):
            rk.id = f"R{n}"
        out.overall_score, out.overall_level = overall_from(out.risks)
        top = ", ".join(f"{r.category} ({r.severity})" for r in out.risks[:3])
        if not out.summary:
            out.summary = (f"Overall risk is {out.overall_level} ({out.overall_score:.0f}/100). "
                           f"Highest-priority risks: {top}. Mitigations should be started before launch.")
        return out
