from ..knowledge import detect_industry, hits, words
from ..models import SWOT, Competitor, CompetitorAnalysis
from .base import BaseAgent
from .idea import DIFF


class CompetitorAgent(BaseAgent):
    key = "competitors"
    title = "Competitor Analysis Agent"
    role = "You map direct and indirect competitors and craft a differentiation strategy. Flag competitor names as needing verification."
    task = ("List 4-6 competitors (type 'direct' or 'indirect') with strengths, weaknesses, pricing, positioning and "
            "threat_level 1-5. Add positioning, differentiation_strategy, competitive_advantages and a SWOT.")
    output_model = CompetitorAnalysis

    def demo(self, state):
        s = state.startup
        _, prof = detect_industry(f"{s.idea} {s.target_market}")
        short, price = prof["short"], prof["price"]
        competitors = [
            Competitor(name=f"Established {short} market leader (archetype)", type="direct",
                       strengths=["Brand trust", "Large customer base", "Broad feature set"],
                       weaknesses=["Slow to innovate", "Generic one-size-fits-all offering", "Higher price"],
                       pricing=f"Premium, about ${price * 1.5:.0f}/month (illustrative)",
                       positioning="Safe, full-featured default choice", threat_level=4),
            Competitor(name=f"Well-funded {short} challenger (archetype)", type="direct",
                       strengths=["Venture funding", "Aggressive marketing", "Modern product"],
                       weaknesses=["Cash burn", "Thin profitability", "Support quality at scale"],
                       pricing=f"Mid-market, about ${price:.0f}/month (illustrative)",
                       positioning="Fast-growing modern alternative", threat_level=4),
            Competitor(name=f"Niche {short} specialist (archetype)", type="direct",
                       strengths=["Deep focus on one segment", "Loyal community"],
                       weaknesses=["Limited reach", "Small team"],
                       pricing=f"Low-to-mid, about ${price * 0.8:.0f}/month (illustrative)",
                       positioning="Specialised and affordable", threat_level=2),
            Competitor(name="Manual / in-house alternatives", type="indirect",
                       strengths=["No extra cost", "Familiar to customers"],
                       weaknesses=["Time-consuming", "Error-prone", "Does not scale"],
                       pricing="Free (hidden time cost)", positioning="Status quo", threat_level=3),
            Competitor(name="Big-tech platform add-ons (archetype)", type="indirect",
                       strengths=["Distribution", "Bundled with existing tools"],
                       weaknesses=["Shallow functionality", "Not tailored to the niche"],
                       pricing="Bundled / low marginal price", positioning="Good-enough bundled feature", threat_level=3),
        ]
        tokens = words(s.idea)
        advantages = [f"Focused on {s.target_market.strip() or 'a clearly defined niche'}",
                      "Small team can iterate and ship faster than incumbents",
                      "Opportunity to design the experience around customer feedback from day one"]
        if hits(tokens, DIFF) >= 2:
            advantages.append("Technology-led differentiation (automation / data / AI) in the core product")
        idea = state.idea
        swot = SWOT(
            strengths=(idea.strengths if idea and idea.strengths else []) + advantages[:2],
            weaknesses=["Limited brand awareness", "Limited budget and team capacity", "Unproven product-market fit"]
                       + (idea.concerns if idea and idea.concerns else []),
            opportunities=["Underserved niche segments", f"Sector growth around {prof['cagr']}% (illustrative)",
                           "Partnerships and community-led distribution"],
            threats=["Incumbents copying features", "Price competition from funded challengers", f"Regulatory change ({prof['reg_note']})"])
        return CompetitorAnalysis(
            competitors=competitors,
            positioning=(f"Position {s.name} as the focused, easy-to-adopt {short} option for "
                         f"{s.target_market.strip() or 'a specific underserved segment'}, priced slightly below the market leader."),
            differentiation_strategy=("Win on a narrow niche first: sharper value proposition, faster onboarding, transparent pricing and "
                                      "responsive support. Avoid feature-for-feature competition with incumbents."),
            competitive_advantages=advantages, swot=swot)

    def postprocess(self, out, state):
        note = " (verify before use)"
        for c in out.competitors:
            if c.name and "archetype" not in c.name.lower() and note.strip() not in c.name:
                c.name += note
        return out
