"""The 10 dashboard pages."""
import re

import pandas as pd
import streamlit as st
from pydantic import ValidationError

from .. import charts, config, database, finance, reports
from ..agents.investor import InvestorAgent
from ..graph import AGENT_ORDER, AGENT_TITLES, run_analysis
from ..llm import LLMClient
from ..models import StartupInput
from . import theme as T

P_HOME, P_NEW, P_IDEA, P_MARKET, P_COMP = "Home", "New Analysis", "Idea Analysis", "Market Research", "Competitors"
P_BM, P_FIN, P_RISK, P_GROWTH, P_INV = "Business Model", "Financial Plan", "Risk Assessment", "Growth Strategy", "Investor Report & Export"

SAMPLES = {
    "EduPath - AI study planner": dict(
        name="EduPath", idea="A mobile app that builds personalised weekly study plans for university students using their course outlines, "
        "deadlines and learning habits, with AI tutoring and progress tracking.", target="University students", location="Pakistan", budget=30000, team=3),
    "FarmFlow - smart farming marketplace": dict(
        name="FarmFlow", idea="A platform that helps small farmers track crops, predict yields with simple data tools and sell their harvest "
        "directly to buyers, reducing middlemen costs.", target="Smallholder farmers and local buyers", location="Pakistan", budget=60000, team=4),
    "ClinicEase - clinic scheduling SaaS": dict(
        name="ClinicEase", idea="A cloud software for small private clinics that automates appointment booking, patient reminders and "
        "billing, reducing no-shows and manual paperwork.", target="Small private clinics", location="Global", budget=80000, team=3),
}


# ------------------------------------------------------------------ helpers
def go(page: str):
    st.session_state["nav"] = page


def make_llm():
    """Return an LLMClient when a key is available and DEMO is not forced; otherwise None (DEMO mode)."""
    if st.session_state.get("force_demo"):
        return None
    key = st.session_state.get("api_key") or config.get_api_key()
    client = LLMClient(api_key=key, model=st.session_state.get("model") or config.DEFAULT_MODEL)
    return client if client.available else None


def need_state():
    s = st.session_state.get("state")
    if s is None:
        T.hero("No analysis loaded", "Run a new analysis or open a saved project to see this page.")
        c1, c2 = st.columns(2)
        c1.button("Start a new analysis", on_click=go, args=(P_NEW,), type="primary")
        c2.button("Go to Home (saved projects)", on_click=go, args=(P_HOME,))
    return s


def mode_badge(s) -> str:
    return T.badge("AI mode (Groq)", "ok") if s.mode == "ai" else T.badge("DEMO mode (rule-based)", "warn")


def header(s, title: str, subtitle: str):
    T.hero(title, f"{s.startup.name} - {subtitle}")
    st.markdown(mode_badge(s), unsafe_allow_html=True)
    for e in s.errors:
        st.warning(T.md(e))


def money(x):
    return reports.money(x)


def slug(name: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_") or "startup"


def sev_label(sev: str) -> str:
    return {"Critical": "🔴 Critical", "High": "🟠 High", "Medium": "🟡 Medium", "Low": "🟢 Low"}.get(sev, sev)


# ------------------------------------------------------------------ 1. Home
def page_home():
    T.hero("AI Startup Strategy Advisor", "Turn a raw startup idea into a complete, data-driven strategy with 8 collaborating AI agents.")
    c1, c2, c3 = st.columns(3)
    with c1:
        T.stat("Agents", "8", "specialised, orchestrated by LangGraph")
    with c2:
        T.stat("Modes", "AI + DEMO", "Groq LLM or deterministic rules")
    with c3:
        T.stat("Outputs", "PDF / DOCX / JSON", "investor-ready reports")
    st.button("Start a new analysis", on_click=go, args=(P_NEW,), type="primary")

    st.subheader("Meet the agents")
    desc = {"idea": "Understands the idea, problem, customers", "market": "TAM/SAM/SOM, trends, gaps (no invented stats)",
            "competitors": "Competitors, positioning, SWOT", "business_model": "Revenue, pricing, Business Model Canvas",
            "financial": "3-year forecast, break-even, cash flow (Python maths)", "risk": "Risk register, probability x impact",
            "growth": "30/90-day plan, channels, KPIs", "investor": "Scores, funding ask, investor-ready report"}
    cols = st.columns(4)
    for n, key in enumerate(AGENT_ORDER):
        with cols[n % 4]:
            st.markdown(f'<div class="agent"><b>{n + 1}. {T.h(AGENT_TITLES[key])}</b><br><small>{T.h(desc[key])}</small></div>', unsafe_allow_html=True)
            st.write("")

    st.subheader("Saved projects")
    try:
        projects = database.list_projects()
    except Exception as exc:
        st.error(f"Could not read the project database: {exc}")
        projects = []
    if not projects:
        st.info("No saved projects yet. Run an analysis and it will be stored here automatically.")
    for p in projects:
        c = st.columns([3, 2, 1, 2, 1, 1])
        c[0].markdown(f"**{T.md(p['name'])}**")
        c[1].caption(T.md(p["industry"] or ""))
        c[2].caption(f"{p['overall_score']:.0f}/100" if p["overall_score"] is not None else "-")
        c[3].caption(T.md(f"{p['recommendation']} - {p['created_at'][:10]}"))
        if c[4].button("Open", key=f"open_{p['id']}"):
            loaded = database.load_project(p["id"])
            if loaded:
                st.session_state["state"], st.session_state["project_id"] = loaded, p["id"]
                st.session_state["nav"] = P_INV
                st.rerun()
        if c[5].button("Delete", key=f"del_{p['id']}"):
            database.delete_project(p["id"])
            if st.session_state.get("project_id") == p["id"]:
                st.session_state["project_id"] = None
            st.rerun()


# ------------------------------------------------------------------ 2. New analysis
def _load_sample():
    sel = st.session_state.get("sample")
    if sel in SAMPLES:
        d = SAMPLES[sel]
        st.session_state.update(f_name=d["name"], f_idea=d["idea"], f_target=d["target"], f_location=d["location"],
                                f_budget=d["budget"], f_team=d["team"])


def page_new():
    T.hero("New Analysis", "Describe your startup idea and let the agents build the strategy.")
    llm = make_llm()
    st.markdown(T.badge("AI mode: Groq API key detected", "ok") if llm else T.badge("DEMO mode: no API key - rule-based agents will be used", "warn"),
                unsafe_allow_html=True)
    st.session_state.setdefault("f_location", "Global")
    st.session_state.setdefault("f_budget", 50000)
    st.session_state.setdefault("f_team", 2)
    st.selectbox("Load an example (optional)", ["-"] + list(SAMPLES), key="sample", on_change=_load_sample)
    c1, c2 = st.columns(2)
    name = c1.text_input("Startup name", key="f_name", placeholder="e.g. EduPath")
    stage = c2.selectbox("Stage", ["Idea", "Prototype", "MVP", "Early revenue"], key="f_stage")
    idea = st.text_area("Describe your startup idea", key="f_idea", height=150,
                        placeholder="What problem do you solve, for whom, and how? The more detail, the better the analysis.")
    c3, c4, c5, c6 = st.columns(4)
    target = c3.text_input("Target customers (optional)", key="f_target")
    location = c4.text_input("Launch location", key="f_location")
    budget = c5.number_input("Available budget (USD)", min_value=0, step=5000, key="f_budget")
    team = c6.number_input("Team size", min_value=1, max_value=500, step=1, key="f_team")
    save = st.checkbox("Save this project to the database", value=True)

    if st.button("Run multi-agent analysis", type="primary"):
        try:
            si = StartupInput(name=name, idea=idea, target_market=target, location=location or "Global",
                              budget_usd=float(budget), team_size=int(team), stage=stage)
        except ValidationError:
            st.error("Please enter a startup name and an idea description of at least 10 characters.")
            return
        bar, status = st.progress(0.0), st.empty()

        def on_step(key, done, total):
            bar.progress(done / total)
            status.markdown(f"**{done}/{total}** - {T.md(AGENT_TITLES.get(key, key))} finished")

        with st.spinner("Agents are collaborating..."):
            state = run_analysis(si, llm, on_step)
        st.session_state["state"] = state
        if save:
            try:
                st.session_state["project_id"] = database.save_project(state, project_id=None)
            except Exception as exc:
                st.warning(f"Analysis finished but saving failed: {exc}")
        st.success("Analysis complete. Use the sidebar to explore each section.")
        for e in state.errors:
            st.warning(T.md(e))
        with st.expander("Agent execution log"):
            for line in state.log:
                st.write(line)
        st.button("Open the investor report", on_click=go, args=(P_INV,), type="primary")


# ------------------------------------------------------------------ 3. Idea
def page_idea():
    s = need_state()
    if not s:
        return
    i = s.idea
    header(s, "Idea Analysis", i.industry)
    c = st.columns([1, 2])
    with c[0]:
        T.show_chart(charts.gauge(i.idea_score, "Initial idea score"), key="idea_gauge")
        T.stat("Uniqueness", f"{i.uniqueness_score:.1f} / 10", "how differentiated the idea appears")
    with c[1]:
        T.card("Summary", i.summary)
        T.card("Problem statement", i.problem_statement, "red")
        T.card("Proposed solution", i.proposed_solution, "green")
        T.card("Target customer profile", i.target_customer_profile, "blue")
    a, b = st.columns(2)
    with a:
        T.card_list("Strengths", i.strengths, "green")
    with b:
        T.card_list("Concerns", i.concerns, "amber")
    T.card_list("Assumptions requiring validation", i.assumptions_to_validate)


# ------------------------------------------------------------------ 4. Market
def page_market():
    s = need_state()
    if not s:
        return
    m = s.market
    header(s, "Market Research", f"Research confidence: {m.confidence.title()}")
    st.warning(T.md(m.disclaimer))
    c = st.columns(4)
    with c[0]:
        T.stat("TAM", money(m.tam), "total addressable (estimate)")
    with c[1]:
        T.stat("SAM", money(m.sam), "serviceable (estimate)")
    with c[2]:
        T.stat("SOM", money(m.som), "obtainable in ~3 years (estimate)")
    with c[3]:
        T.stat("Assumed growth", f"{m.growth_rate_pct:.1f}% / yr", "illustrative")
    a, b = st.columns([3, 2])
    with a:
        T.show_chart(charts.market_funnel(m), key="mkt_funnel")
    with b:
        T.card("Market overview", m.overview)
        T.card("Demand analysis", m.demand_analysis, "blue")
    x, y = st.columns(2)
    with x:
        T.card_list("Market trends", m.trends)
    with y:
        T.card_list("Opportunities", m.opportunities, "green")
    T.card_list("Research gaps (what is NOT yet known)", m.research_gaps, "amber")
    st.subheader("Data points and their basis")
    T.show_df(pd.DataFrame([{"Item": d.label, "Value": d.value, "Basis": d.basis.title(), "Note": d.note} for d in m.data_points]))
    st.caption("Basis: Verified = backed by a cited source; Assumption = reasoned guess; Illustrative = placeholder for demonstration.")


# ------------------------------------------------------------------ 5. Competitors
def page_competitors():
    s = need_state()
    if not s:
        return
    c = s.competitors
    header(s, "Competitor Analysis", "direct and indirect competition")
    T.show_df(pd.DataFrame([{"Competitor": x.name, "Type": x.type.title(), "Pricing": x.pricing, "Positioning": x.positioning,
                             "Threat (1-5)": x.threat_level} for x in c.competitors]))
    T.show_chart(charts.competitor_chart(c), key="comp_chart")
    for x in c.competitors:
        with st.expander(f"{x.name} - threat {x.threat_level}/5"):
            a, b = st.columns(2)
            a.markdown("**Strengths**\n" + "\n".join(f"- {T.md(v)}" for v in x.strengths))
            b.markdown("**Weaknesses**\n" + "\n".join(f"- {T.md(v)}" for v in x.weaknesses))
    T.card("Competitive positioning", c.positioning)
    T.card("Differentiation strategy", c.differentiation_strategy, "green")
    T.card_list("Competitive advantages", c.competitive_advantages, "blue")
    st.subheader("SWOT analysis")
    r1 = st.columns(2)
    with r1[0]:
        T.card_list("Strengths", c.swot.strengths, "green")
    with r1[1]:
        T.card_list("Weaknesses", c.swot.weaknesses, "red")
    r2 = st.columns(2)
    with r2[0]:
        T.card_list("Opportunities", c.swot.opportunities, "blue")
    with r2[1]:
        T.card_list("Threats", c.swot.threats, "amber")


# ------------------------------------------------------------------ 6. Business model
def page_bm():
    s = need_state()
    if not s:
        return
    b = s.business_model
    header(s, "Business Model", b.model_type)
    a, c = st.columns([2, 3])
    with a:
        T.show_chart(charts.revenue_mix_pie(b), key="bm_pie")
    with c:
        T.card("Pricing strategy", b.pricing_strategy)
        T.show_df(pd.DataFrame([{"Stream": r.name, "Description": r.description, "Share": f"{r.share_pct:.0f}%"} for r in b.revenue_streams]))
    st.subheader("Pricing tiers")
    cols = st.columns(max(1, len(b.price_tiers)))
    for col, t in zip(cols, b.price_tiers):
        with col:
            T.card(f"{t.name} - ${t.price_monthly:,.2f}/mo", "; ".join(t.features))
    st.subheader("Business Model Canvas")
    items = list(b.canvas.items())
    for r in range(0, len(items), 3):
        cols = st.columns(3)
        for col, (k, v) in zip(cols, items[r:r + 3]):
            with col:
                T.card_list(k, v, "blue" if r == 0 else "green" if r == 3 else "amber")
    x, y = st.columns(2)
    with x:
        T.card_list("Customer segments", b.customer_segments)
        T.card_list("Acquisition channels", b.acquisition_channels)
        T.card("Retention strategy", b.retention_strategy)
    with y:
        T.card_list("Monetization methods", b.monetization_methods)
        T.card_list("Key partnerships", b.key_partnerships)
        T.card_list("Cost structure", b.cost_structure)


# ------------------------------------------------------------------ 7. Financial
def page_fin():
    s = need_state()
    if not s:
        return
    f = s.financial
    header(s, "Financial Plan", "3-year projection - ESTIMATES computed with Python formulas")
    st.info("All numbers below are estimates derived from the visible assumptions. Use the what-if panel to test your own.")
    c = st.columns(4)
    with c[0]:
        T.stat("Start-up investment", money(f.startup_investment))
    with c[1]:
        T.stat("Monthly operating cost", money(f.monthly_operating_cost), "month 1, incl. COGS")
    with c[2]:
        T.stat("Funding required", money(f.funding_required), "incl. 20% buffer")
    with c[3]:
        T.stat("Break-even", f"Month {f.break_even_month}" if f.break_even_month else "> 36 months")
    d = st.columns(4)
    with d[0]:
        T.stat("Feasibility score", f"{f.feasibility_score:.0f}/100", f.feasibility_label)
    with d[1]:
        T.stat("LTV : CAC", f"{f.ltv_cac_ratio:.1f}", f"LTV {money(f.ltv)} / CAC {money(f.cac)}")
    with d[2]:
        T.stat("Break-even customers", f"{f.break_even_customers:,.0f}" if f.break_even_customers else "n/a")
    with d[3]:
        T.stat("Year-3 net margin", f"{f.net_margin_pct:.0f}%", f"gross {f.gross_margin_pct:.0f}%")
    a, b = st.columns(2)
    with a:
        T.show_chart(charts.revenue_chart(f), key="fin_rev")
    with b:
        T.show_chart(charts.cash_chart(f), key="fin_cash")
    a, b = st.columns(2)
    with a:
        T.show_chart(charts.customers_chart(f), key="fin_cust")
    with b:
        T.show_chart(charts.yearly_chart(f), key="fin_year")
    st.subheader("Profit and loss projection")
    T.show_df(pd.DataFrame([{"Year": f"Year {y.year}", "Revenue": money(y.revenue), "COGS": money(y.cogs), "Gross profit": money(y.gross_profit),
                             "Operating costs": money(y.opex), "Net profit": money(y.net_profit), "Customers": f"{y.ending_customers:,.0f}",
                             "Ending cash": money(y.ending_cash)} for y in f.yearly]))
    a, b = st.columns(2)
    with a:
        st.subheader("Assumptions")
        x = f.assumptions
        T.show_df(pd.DataFrame([
            ["Price / customer / month", f"${x.price_per_customer_monthly:,.2f}"], ["Initial customers", f"{x.initial_customers:,.0f}"],
            ["New customers (month 1)", f"{x.base_new_customers_monthly:,.1f}"], ["Acquisition growth / month", f"{x.monthly_growth_pct:.1f}%"],
            ["Monthly churn", f"{x.monthly_churn_pct:.1f}%"], ["COGS", f"{x.cogs_pct:.0f}% of revenue"],
            ["Marketing", f"{x.marketing_pct_of_revenue:.0f}% of revenue + ${x.marketing_base_monthly:,.0f}"], ["Tax rate", f"{x.tax_rate_pct:.0f}%"],
            ["CAC", f"${x.customer_acquisition_cost:,.0f}"]], columns=["Assumption", "Value"]))
    with b:
        st.subheader("Cost inputs")
        T.show_df(pd.DataFrame([[k, money(v), "one-time"] for k, v in x.startup_costs.items()] +
                               [[k, money(v), "monthly"] for k, v in x.monthly_fixed_costs.items()], columns=["Item", "Cost", "Type"]))
    with st.expander("What-if scenario (recalculates instantly, no AI call)", expanded=False):
        x = f.assumptions
        s1, s2, s3 = st.columns(3)
        price = s1.slider("Price per customer / month ($)", 1.0, max(200.0, x.price_per_customer_monthly * 3), float(x.price_per_customer_monthly), key="wi_price")
        growth = s2.slider("Acquisition growth / month (%)", 0.0, 15.0, float(x.monthly_growth_pct), 0.5, key="wi_growth")
        churn = s3.slider("Monthly churn (%)", 0.0, 20.0, float(x.monthly_churn_pct), 0.5, key="wi_churn")
        s4, s5, s6 = st.columns(3)
        new = s4.slider("New customers in month 1", 0.0, max(200.0, x.base_new_customers_monthly * 3), float(x.base_new_customers_monthly), 1.0, key="wi_new")
        cogs = s5.slider("COGS (% of revenue)", 0.0, 80.0, float(x.cogs_pct), 1.0, key="wi_cogs")
        mkt = s6.slider("Marketing (% of revenue)", 0.0, 50.0, float(x.marketing_pct_of_revenue), 1.0, key="wi_mkt")
        sc = finance.apply_feasibility(finance.project(x.model_copy(update=dict(
            price_per_customer_monthly=price, monthly_growth_pct=growth, monthly_churn_pct=churn,
            base_new_customers_monthly=new, cogs_pct=cogs, marketing_pct_of_revenue=mkt))), s.startup.budget_usd)
        m = st.columns(4)
        m[0].metric("Break-even", f"Month {sc.break_even_month}" if sc.break_even_month else "> 36 months")
        m[1].metric("Funding required", money(sc.funding_required), money(sc.funding_required - f.funding_required))
        m[2].metric("Year-3 net profit", money(sc.yearly[-1].net_profit), money(sc.yearly[-1].net_profit - f.yearly[-1].net_profit))
        m[3].metric("Feasibility", f"{sc.feasibility_score:.0f}/100", f"{sc.feasibility_score - f.feasibility_score:+.0f}")
        T.show_chart(charts.cash_chart(sc), key="wi_cash")
        if st.button("Apply this scenario to the project"):
            s.financial = sc
            if s.investor and s.risk:
                s.investor = InvestorAgent().postprocess(s.investor, s)
            st.session_state["state"] = s
            st.success("Scenario applied. The investor report scores were updated.")
            st.rerun()
    with st.expander("Monthly cash-flow table"):
        T.show_df(finance.to_dataframe(f).round(1))
    st.caption(T.md(" ".join(f.notes)))


# ------------------------------------------------------------------ 8. Risk
def page_risk():
    s = need_state()
    if not s:
        return
    r = s.risk
    header(s, "Risk Assessment", f"overall risk {r.overall_level}")
    c = st.columns(3)
    with c[0]:
        T.stat("Overall risk score", f"{r.overall_score:.0f}/100", r.overall_level)
    with c[1]:
        T.stat("Risks identified", str(len(r.risks)))
    with c[2]:
        T.stat("Critical / High", str(sum(x.severity in ("Critical", "High") for x in r.risks)))
    T.card("Summary", r.summary)
    a, b = st.columns(2)
    with a:
        T.show_chart(charts.risk_matrix(r), key="risk_matrix")
    with b:
        T.show_chart(charts.risk_by_category(r), key="risk_cat")
    st.subheader("Risk register")
    T.show_df(pd.DataFrame([{"ID": x.id, "Category": x.category.title(), "Risk": x.description, "Probability": x.probability,
                             "Impact": x.impact, "Score": x.score, "Severity": sev_label(x.severity)} for x in r.risks]))
    st.subheader("Mitigation plan")
    for x in r.risks:
        with st.expander(f"{x.id} - {sev_label(x.severity)} - {x.category.title()}: {x.description[:80]}"):
            st.markdown(f"**Mitigation:** {T.md(x.mitigation)}")


# ------------------------------------------------------------------ 9. Growth
def page_growth():
    s = need_state()
    if not s:
        return
    g = s.growth
    header(s, "Growth and Execution Strategy", "roadmap, channels, KPIs")
    t = st.tabs(["Launch roadmap", "30-day plan", "90-day roadmap", "Marketing & acquisition", "KPIs", "Scaling & milestones"])
    with t[0]:
        cols = st.columns(len(g.launch_roadmap) or 1)
        for col, p in zip(cols, g.launch_roadmap):
            with col:
                T.card_list(f"{p.phase} ({p.timeframe})", p.goals)
    with t[1]:
        cols = st.columns(2)
        for n, w in enumerate(g.plan_30_days):
            with cols[n % 2]:
                T.card_list(f"{w.period}: {w.focus}", w.actions, "blue")
    with t[2]:
        T.show_df(pd.DataFrame([{"When": m.timeframe, "Milestone": m.milestone, "Success metric": m.success_metric} for m in g.roadmap_90_days]))
    with t[3]:
        T.card("Marketing strategy", g.marketing_strategy)
        a, b = st.columns([2, 3])
        with a:
            T.show_chart(charts.channel_pie(g), key="gr_pie")
        with b:
            T.show_df(pd.DataFrame([{"Channel": c.name, "Priority": c.priority, "Budget": f"{c.budget_pct:.0f}%", "Tactic": c.tactic} for c in g.marketing_channels]))
        T.card_list("Customer acquisition plan", g.acquisition_plan, "green")
        T.card("Growth strategy", g.growth_strategy, "blue")
    with t[4]:
        T.show_df(pd.DataFrame([{"KPI": k.name, "Target": k.target, "Frequency": k.frequency, "What it measures": k.description} for k in g.kpis]))
    with t[5]:
        T.card_list("Scaling strategy", g.scaling_strategy, "green")
        T.show_df(pd.DataFrame([{"When": m.timeframe, "Milestone": m.milestone, "Success metric": m.success_metric} for m in g.execution_milestones]))


# ------------------------------------------------------------------ 10. Investor + export
def page_investor():
    s = need_state()
    if not s:
        return
    v = s.investor
    header(s, "Investor Report & Export", "final recommendation and downloads")
    kind = "ok" if v.overall_score >= 70 else "warn" if v.overall_score >= 40 else "bad"
    a, b = st.columns([1, 1])
    with a:
        T.show_chart(charts.gauge(v.overall_score, "Overall startup score"), key="inv_gauge")
        st.markdown(T.badge(f"Recommendation: {v.recommendation}", kind), unsafe_allow_html=True)
        T.stat("Estimated funding ask", money(v.funding_ask), "estimate - validate before pitching")
    with b:
        T.show_chart(charts.score_radar(v), key="inv_radar")
    T.card("Executive summary", v.executive_summary)
    T.card("Investment thesis", v.investment_thesis, "blue")
    x, y = st.columns(2)
    with x:
        T.card_list("Highlights", v.highlights, "green")
        T.card_list("Key risks", v.key_risks, "red")
    with y:
        T.show_chart(charts.use_of_funds_pie(v), key="inv_funds")
        T.card_list("Traction milestones", v.traction_milestones)
    T.card("Verdict", v.verdict, "amber")
    x, y = st.columns(2)
    with x:
        T.card_list("Next steps", v.next_steps)
    with y:
        T.card_list("Pitch outline", v.pitch_outline)

    st.subheader("Download reports")
    base = slug(s.startup.name)
    d = st.columns(3)
    try:
        d[0].download_button("Download PDF report", reports.to_pdf(s), f"{base}_strategy_report.pdf", "application/pdf")
        d[1].download_button("Download Word (DOCX) report", reports.to_docx(s), f"{base}_strategy_report.docx",
                             "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        d[2].download_button("Download JSON data", reports.to_json(s), f"{base}_strategy_data.json", "application/json")
    except Exception as exc:
        st.error(f"Report generation failed: {exc}")

    st.subheader("Project storage")
    c = st.columns(2)
    if c[0].button("Save project to database"):
        try:
            st.session_state["project_id"] = database.save_project(s, project_id=st.session_state.get("project_id"))
            st.success(f"Saved (project id {st.session_state['project_id']}).")
        except Exception as exc:
            st.error(f"Save failed: {exc}")
    c[1].button("Start another analysis", on_click=go, args=(P_NEW,))
    with st.expander("Agent execution log"):
        for line in s.log:
            st.write(line)


PAGES = {P_HOME: page_home, P_NEW: page_new, P_IDEA: page_idea, P_MARKET: page_market, P_COMP: page_competitors,
         P_BM: page_bm, P_FIN: page_fin, P_RISK: page_risk, P_GROWTH: page_growth, P_INV: page_investor}
