from ..knowledge import detect_industry
from ..models import KPI, Channel, GrowthStrategy, Milestone, Phase, WeeklyPlan
from .base import BaseAgent


class GrowthAgent(BaseAgent):
    key = "growth"
    title = "Growth and Execution Strategy Agent"
    role = "You turn the strategy into a launch roadmap, 30/90-day plans, channels, KPIs and scaling strategy."
    task = ("Produce launch_roadmap (phases), plan_30_days (4 weekly plans), roadmap_90_days, marketing_channels (budget_pct sums to ~100), "
            "marketing_strategy, acquisition_plan, growth_strategy, scaling_strategy, kpis and execution_milestones.")
    output_model = GrowthStrategy

    def demo(self, state):
        s = state.startup
        _, prof = detect_industry(f"{s.idea} {s.target_market}")
        b2b = prof["b2b"]
        fin = state.financial
        m3 = fin.monthly[2].customers if fin and len(fin.monthly) >= 3 else 50
        m12 = fin.monthly[11].customers if fin and len(fin.monthly) >= 12 else 200
        price = fin.assumptions.price_per_customer_monthly if fin else prof["price"]
        names = (["LinkedIn outbound and direct sales", "Content marketing and webinars", "Partnerships and resellers", "Industry events", "Paid search (test)"]
                 if b2b else
                 ["Social media and short-form video", "SEO and content", "Referral programme", "Community and partnerships", "Paid ads (test)"])
        tactics = ["Daily outreach with a clear problem-led message", "Weekly useful content that answers customer questions",
                   "Incentivise word of mouth and co-marketing", "Show up where the target customers already gather",
                   "Small experiments with strict CAC limits"]
        channels = [Channel(name=n, priority=p, budget_pct=b, tactic=t)
                    for n, p, b, t in zip(names, ["High", "High", "Medium", "Medium", "Low"], [30, 25, 20, 15, 10], tactics)]
        return GrowthStrategy(
            launch_roadmap=[
                Phase(phase="Validate", timeframe="Month 0-1", goals=["Customer interviews", "Landing page and waitlist", "Define MVP scope"]),
                Phase(phase="Build", timeframe="Month 1-3", goals=["Ship MVP", "Onboard pilot users", "Set up analytics"]),
                Phase(phase="Launch", timeframe="Month 3-6", goals=["Public launch", "First paying customers", "Iterate pricing"]),
                Phase(phase="Grow", timeframe="Month 6-12", goals=["Scale best channels", "Improve retention", "Prepare funding round"]),
                Phase(phase="Scale", timeframe="Year 2-3", goals=["Expand segments or regions", "Add partnerships", "Build the team"]),
            ],
            plan_30_days=[
                WeeklyPlan(period="Week 1", focus="Customer discovery", actions=["Interview 10 target customers", "Document top 3 pain points", "List assumptions to test"]),
                WeeklyPlan(period="Week 2", focus="Validation", actions=["Launch landing page with waitlist", "Test two price points", "Analyse competitors' reviews"]),
                WeeklyPlan(period="Week 3", focus="MVP definition", actions=["Prioritise must-have features", "Create wireframes", "Choose tech stack and set up repo"]),
                WeeklyPlan(period="Week 4", focus="Build and recruit pilots", actions=["Start MVP development", "Recruit 10 pilot users", "Set up KPI dashboard"]),
            ],
            roadmap_90_days=[
                Milestone(timeframe="Day 30", milestone="Problem and price validated", success_metric="10+ interviews, 50+ waitlist sign-ups"),
                Milestone(timeframe="Day 60", milestone="MVP in pilot users' hands", success_metric="10+ active pilot users, weekly feedback loop"),
                Milestone(timeframe="Day 90", milestone="First paying customers", success_metric=f"~{max(5, int(m3 * 0.5))} paying customers at about ${price:.0f}/month"),
            ],
            marketing_channels=channels,
            marketing_strategy=(f"Lead with problem-focused content and direct conversations with {s.target_market.strip() or 'the niche audience'}. "
                                "Double down on the one or two channels with the best CAC after 8 weeks of testing."),
            acquisition_plan=["Build a waitlist before launch", "Offer early-adopter pricing for testimonials and case studies",
                              "Launch a referral incentive after the first 20 customers", "Convert pilots into reference customers"],
            growth_strategy=("Land with a narrow niche, prove retention, then expand through adjacent segments, partnerships and "
                             "higher-priced tiers. Growth follows retention: fix churn before scaling spend."),
            scaling_strategy=["Automate onboarding and support", "Introduce annual plans to improve cash flow",
                              "Hire for the biggest bottleneck first", "Explore adjacent segments or regions after product-market fit"],
            kpis=[
                KPI(name="Paying customers", target=f"~{int(m3)} by month 3, ~{int(m12)} by month 12 (plan)", frequency="Weekly", description="Active paying accounts"),
                KPI(name="Monthly recurring revenue", target="Growing >10% month over month", frequency="Monthly", description="Recurring revenue run-rate"),
                KPI(name="Customer acquisition cost", target=f"<= ${fin.cac:.0f}" if fin else "Below 1/3 of LTV", frequency="Monthly", description="Sales and marketing spend per new customer"),
                KPI(name="Monthly churn", target=f"<= {fin.assumptions.monthly_churn_pct:.1f}%" if fin else "<= 4%", frequency="Monthly", description="Share of customers lost each month"),
                KPI(name="LTV:CAC ratio", target=">= 3", frequency="Quarterly", description="Unit-economics health"),
                KPI(name="Activation rate", target=">= 40% of sign-ups", frequency="Weekly", description="Users reaching first value"),
                KPI(name="Net Promoter Score", target=">= 30", frequency="Quarterly", description="Customer advocacy"),
                KPI(name="Cash runway", target=">= 6 months", frequency="Monthly", description="Months of cash remaining"),
            ],
            execution_milestones=[
                Milestone(timeframe="Month 3", milestone="MVP launched", success_metric="Pilot feedback score >= 7/10"),
                Milestone(timeframe="Month 6", milestone="Product-market-fit signals", success_metric="Retention stable, referrals appearing"),
                Milestone(timeframe="Month 12", milestone="Repeatable growth engine", success_metric=f"~{int(m12)} customers; funding round ready"),
                Milestone(timeframe="Month 24", milestone="Break-even path clear",
                          success_metric=(f"Break-even projected around month {fin.break_even_month}" if fin and fin.break_even_month else "Unit economics improving")),
            ])
