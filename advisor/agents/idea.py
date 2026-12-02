import re

from ..knowledge import detect_industry, hits, seed, words
from ..models import IdeaAnalysis
from .base import BaseAgent

PROBLEM = ["problem", "struggl", "hard", "difficult", "expens", "slow", "waste", "pain", "lack", "inefficien", "manual", "complex", "costly", "unreliable"]
DIFF = ["ai", "automat", "platform", "app", "marketplace", "subscription", "data", "smart", "personal", "real-time", "predict", "mobile", "cloud"]
CUSTOMER = ["for", "student", "business", "owner", "patient", "farmer", "teacher", "small", "user", "customer", "parent", "team", "freelanc", "compan"]


class IdeaAgent(BaseAgent):
    key = "idea"
    title = "Startup Idea Analysis Agent"
    role = "You analyse raw startup ideas: problem, customers, solution, industry, uniqueness and assumptions."
    task = ("Analyse the startup idea. Provide summary, problem_statement, proposed_solution, target_customer_profile, "
            "industry, uniqueness_score (0-10), idea_score (0-100), assumptions_to_validate, strengths and concerns.")
    output_model = IdeaAnalysis

    def demo(self, state):
        s = state.startup
        text = f"{s.idea} {s.target_market}"
        _, prof = detect_industry(text)
        tokens = words(text)
        n = len(tokens)
        clarity = min(n / 40, 1) * 20
        problem = min(hits(tokens, PROBLEM) / 2, 1) * 15
        customer = 15 if s.target_market.strip() else (7 if hits(tokens, CUSTOMER) else 0)
        diff_hits = hits(tokens, DIFF)
        diff = min(diff_hits / 3, 1) * 20
        niche = 10 if s.location.strip().lower() not in ("", "global") else 5
        var = seed(s.name + s.idea, 11)
        idea_score = round(min(95.0, 20 + clarity + problem + customer + diff + niche + var * 0.5), 1)
        uniqueness = round(max(1.0, min(10.0, 3 + diff_hits * 1.2 + seed(s.idea, 3))), 1)

        first = re.split(r"(?<=[.!?])\s", s.idea.strip())[0][:220]
        audience = s.target_market.strip() or (
            f"{'Small and mid-sized businesses' if prof['b2b'] else 'Individual consumers'} "
            f"in the {prof['short']} space ({s.location})")
        strengths, concerns = [], []
        (strengths if clarity >= 14 else concerns).append(
            "Idea is described in good detail" if clarity >= 14 else "Idea description is short; add detail on how it works")
        (strengths if problem >= 7 else concerns).append(
            "A concrete customer pain point is articulated" if problem >= 7 else "The customer problem is not clearly stated")
        (strengths if customer >= 7 else concerns).append(
            "Target customer is identified" if customer >= 7 else "Target customer is not specific enough")
        if diff_hits >= 2:
            strengths.append("Technology-led angle gives room for differentiation")
        else:
            concerns.append("Differentiation versus existing solutions is unclear")

        assumptions = [
            f"Target customers will pay roughly ${prof['price']}/month for this solution (unvalidated).",
            "The problem is frequent and painful enough that customers will change current behaviour.",
            "Customers can be reached through affordable channels (CAC well below customer lifetime value).",
            f"An MVP can be built within the available budget (${s.budget_usd:,.0f}) by a team of {s.team_size}.",
        ]
        if prof["regulated"]:
            assumptions.append(f"Compliance with {prof['reg_note']} can be achieved at reasonable cost.")
        return IdeaAnalysis(
            summary=f"{s.name} is a {prof['short']} startup concept: {first}",
            problem_statement=(f"{audience} face friction, cost or limited access in {prof['name']} "
                               f"that existing options do not fully solve. Core pain point as described: {first}"),
            proposed_solution=f"{s.name} proposes: {s.idea.strip()[:400]}",
            target_customer_profile=audience, industry=prof["name"],
            uniqueness_score=uniqueness, idea_score=idea_score,
            assumptions_to_validate=assumptions, strengths=strengths, concerns=concerns)
