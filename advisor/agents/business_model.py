from ..knowledge import detect_industry
from ..models import BusinessModelPlan, PriceTier, RevenueStream
from .base import BaseAgent


def blended_price(plan_or_tiers) -> float:
    """Weighted average monthly price across tiers (50% basic / 35% standard / 15% premium)."""
    tiers = [t.price_monthly for t in plan_or_tiers if t.price_monthly > 0]
    if not tiers:
        return 0.0
    weights = [0.5, 0.35, 0.15][: len(tiers)]
    return round(sum(p * w for p, w in zip(tiers, weights)) / sum(weights), 2)


class BusinessModelAgent(BaseAgent):
    key = "business_model"
    title = "Business Model Agent"
    role = "You design the business model, pricing, channels, retention and the Business Model Canvas."
    task = ("Recommend model_type, revenue_streams (share_pct sums to ~100), pricing_strategy, 3 price_tiers, customer_segments, "
            "acquisition_channels, retention_strategy, monetization_methods, key_partnerships, cost_structure and a canvas dict with "
            "the 9 standard Business Model Canvas blocks.")
    output_model = BusinessModelPlan

    def demo(self, state):
        s = state.startup
        _, prof = detect_industry(f"{s.idea} {s.target_market}")
        p, b2b = prof["price"], prof["b2b"]
        tiers = [
            PriceTier(name="Basic", price_monthly=round(p * 0.5, 2), features=["Core features", "Email support", "Limited usage"]),
            PriceTier(name="Standard", price_monthly=round(p, 2), features=["All core features", "Priority support", "Reports and exports"]),
            PriceTier(name="Premium", price_monthly=round(p * 2.5, 2), features=["Advanced analytics", "Integrations", "Dedicated support"]),
        ]
        streams = [
            RevenueStream(name="Core subscriptions", description="Recurring tiered plans", share_pct=70),
            RevenueStream(name="Premium add-ons", description="Advanced features and usage upgrades", share_pct=15),
            RevenueStream(name="Partnerships and referrals", description="Revenue share with complementary providers", share_pct=10),
            RevenueStream(name="Onboarding and services", description="Setup, training and customisation", share_pct=5),
        ]
        segments = [s.target_market.strip() or ("Small and mid-sized businesses" if b2b else "Early-adopter consumers"),
                    "Power users willing to pay for premium features",
                    "Partner organisations that can resell or refer"]
        channels = (["Direct outreach (LinkedIn / email)", "Content marketing and webinars", "Resellers and partners", "Industry events"]
                    if b2b else
                    ["Social media and short-form video", "Search engine optimisation", "Referral programme", "Communities and influencers"])
        partners = ["Cloud and infrastructure providers", "Payment gateway", "Industry associations or communities",
                    "System integrators / resellers" if b2b else "Creators and influencers"]
        costs = ["Team salaries", "Cloud hosting and software tools", "Customer acquisition (marketing and sales)",
                 "Customer support", "Legal, compliance and accounting"]
        return BusinessModelPlan(
            model_type=prof["model"], revenue_streams=streams,
            pricing_strategy=("Value-based tiered pricing with a low-friction entry plan, annual-plan discounts and transparent upgrades. "
                              "Test price points with real customers before launch."),
            price_tiers=tiers, customer_segments=segments, acquisition_channels=channels,
            retention_strategy=("Strong onboarding, usage-triggered reminders, regular feature releases driven by feedback, "
                                "and proactive outreach to at-risk accounts."),
            monetization_methods=["Recurring subscriptions", "Tier upgrades", "Partner revenue share", "Paid onboarding"],
            key_partnerships=partners, cost_structure=costs,
            canvas={
                "Key Partners": partners[:3],
                "Key Activities": ["Product development", "Marketing and sales", "Customer success"],
                "Key Resources": ["Engineering team", "Brand and community", "Customer data and insights"],
                "Value Propositions": [f"Focused {prof['short']} solution", "Faster, simpler and more affordable than incumbents"],
                "Customer Relationships": ["Self-service with excellent onboarding", "Responsive support", "Community"],
                "Channels": channels[:3],
                "Customer Segments": segments,
                "Cost Structure": costs[:4],
                "Revenue Streams": [r.name for r in streams],
            })
