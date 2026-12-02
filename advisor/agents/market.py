from ..knowledge import detect_industry
from ..models import MarketDataPoint, MarketResearch
from .base import BaseAgent


class MarketAgent(BaseAgent):
    key = "market"
    title = "Market Research Agent"
    role = ("You size markets and describe trends. You have NO live data access, so every figure must be an "
            "assumption or illustrative estimate; never present invented numbers as verified facts.")
    task = ("Estimate TAM, SAM, SOM in USD (tam >= sam >= som), growth_rate_pct, trends, opportunities, demand_analysis, "
            "research_gaps, confidence (low/medium/high) and data_points. Each data point needs a basis of "
            "'verified' (only if you can cite a real source), 'assumption' or 'illustrative'.")
    output_model = MarketResearch

    def demo(self, state):
        s = state.startup
        _, prof = detect_industry(f"{s.idea} {s.target_market}")
        glob = s.location.strip().lower() in ("", "global", "worldwide")
        tam = prof["tam_bn"] * 1e9 * (1.0 if glob else 0.12)
        sam = tam * (0.06 if prof["b2b"] else 0.08)
        som = sam * (0.005 if s.budget_usd >= 250000 else 0.0025)
        scope = "global" if glob else f"{s.location} (approximated as a share of the global market)"
        return MarketResearch(
            overview=(f"The {prof['name']} market is used here as the reference market, scoped to {scope}. "
                      f"Sizing is an illustrative top-down estimate; no live market data was retrieved."),
            tam=tam, sam=sam, som=som, growth_rate_pct=prof["cagr"],
            demand_analysis=(f"Demand is expected to come from {'organisations seeking efficiency' if prof['b2b'] else 'consumers seeking convenience and lower cost'}. "
                             f"Actual demand must be validated through interviews, surveys and landing-page tests."),
            trends=list(prof["trends"]),
            opportunities=[
                f"Serve a clearly defined niche segment within {prof['short']} before expanding.",
                "Differentiate with better user experience and faster onboarding than incumbents.",
                "Use partnerships and communities as low-cost distribution channels.",
                "Add data-driven personalisation as a defensible long-term advantage.",
            ],
            research_gaps=[
                "No primary customer research (interviews/surveys) has been done yet.",
                "No verified third-party market-size data was retrieved in this run.",
                "Willingness-to-pay and price sensitivity are untested.",
                f"Regulatory impact ({prof['reg_note']}) has not been quantified.",
            ],
            confidence="low",
            data_points=[
                MarketDataPoint(label="TAM", value=f"${tam:,.0f}", basis="illustrative", note="Reference-industry size scaled to the selected region"),
                MarketDataPoint(label="SAM", value=f"${sam:,.0f}", basis="assumption", note="Share of TAM reachable by the proposed model"),
                MarketDataPoint(label="SOM", value=f"${som:,.0f}", basis="assumption", note="Realistic 3-year obtainable share"),
                MarketDataPoint(label="Annual growth", value=f"{prof['cagr']}%", basis="illustrative", note="Typical sector growth assumption"),
                MarketDataPoint(label="Target price", value=f"${prof['price']}/month", basis="assumption", note="To be validated with customers"),
            ])

    def postprocess(self, out, state):
        # Enforce TAM >= SAM >= SOM
        if out.tam <= 0:
            out.tam = out.sam or out.som or 1.0
        if out.sam <= 0 or out.sam > out.tam:
            out.sam = out.tam * 0.08
        if out.som <= 0 or out.som > out.sam:
            out.som = out.sam * 0.0025
        # No live data source exists, so nothing can be "verified" and confidence is capped
        for dp in out.data_points:
            if dp.basis == "verified":
                dp.basis = "assumption"
                dp.note = (dp.note + " (unverified: no source retrieved)").strip()
        if out.confidence == "high":
            out.confidence = "medium"
        return out
