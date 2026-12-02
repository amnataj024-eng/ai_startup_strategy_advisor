"""Plotly figures used by the dashboard."""
import plotly.graph_objects as go

from .finance import to_dataframe
from .models import AdvisorState

PALETTE = ["#6366F1", "#06B6D4", "#10B981", "#F59E0B", "#EF4444", "#8B5CF6", "#EC4899"]
SEV_COLORS = {"Critical": "#DC2626", "High": "#F97316", "Medium": "#F59E0B", "Low": "#10B981"}


def _layout(fig, title="", height=360):
    fig.update_layout(title=dict(text=title, x=0.01, font=dict(size=15)), height=height, margin=dict(l=10, r=10, t=50, b=10),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=-0.15),
                      font=dict(family="Inter, Segoe UI, sans-serif"))
    return fig


def gauge(value: float, title: str, height=250):
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=round(value, 1), title={"text": title},
        gauge={"axis": {"range": [0, 100]}, "bar": {"color": "#6366F1"},
               "steps": [{"range": [0, 40], "color": "rgba(239,68,68,0.25)"}, {"range": [40, 70], "color": "rgba(245,158,11,0.25)"},
                         {"range": [70, 100], "color": "rgba(16,185,129,0.25)"}]}))
    return _layout(fig, height=height)


def market_funnel(m):
    fig = go.Figure(go.Funnel(y=["TAM (total)", "SAM (serviceable)", "SOM (obtainable)"], x=[m.tam, m.sam, m.som],
                              textinfo="text", text=[f"${v:,.0f}" for v in (m.tam, m.sam, m.som)],
                              marker={"color": PALETTE[:3]}))
    return _layout(fig, "Market size (illustrative estimates, USD)")


def competitor_chart(c):
    names = [x.name.replace(" (archetype)", "")[:32] for x in c.competitors]
    fig = go.Figure(go.Bar(x=[x.threat_level for x in c.competitors], y=names, orientation="h",
                           marker_color=[PALETTE[0] if x.type == "direct" else PALETTE[1] for x in c.competitors],
                           text=[x.type for x in c.competitors], textposition="inside"))
    fig.update_xaxes(range=[0, 5], title="Threat level (1-5)")
    fig.update_yaxes(autorange="reversed")
    return _layout(fig, "Competitor threat level")


def revenue_chart(plan):
    df = to_dataframe(plan)
    fig = go.Figure()
    fig.add_bar(x=df["month"], y=df["revenue"], name="Revenue", marker_color=PALETTE[0])
    fig.add_scatter(x=df["month"], y=df["net_profit"], name="Net profit", line=dict(color=PALETTE[2], width=3))
    fig.update_xaxes(title="Month")
    return _layout(fig, "Monthly revenue and net profit (estimates)")


def cash_chart(plan):
    df = to_dataframe(plan)
    fig = go.Figure(go.Scatter(x=df["month"], y=df["cumulative_cash"], fill="tozeroy", line=dict(color=PALETTE[3], width=3), name="Cumulative cash"))
    fig.add_hline(y=0, line_dash="dash", line_color="#94A3B8")
    fig.update_xaxes(title="Month")
    return _layout(fig, "Cumulative cash position (before external funding)")


def customers_chart(plan):
    df = to_dataframe(plan)
    fig = go.Figure(go.Scatter(x=df["month"], y=df["customers"], line=dict(color=PALETTE[1], width=3), fill="tozeroy"))
    fig.update_xaxes(title="Month")
    return _layout(fig, "Projected active customers")


def yearly_chart(plan):
    ys = [f"Year {y.year}" for y in plan.yearly]
    fig = go.Figure()
    fig.add_bar(x=ys, y=[y.revenue for y in plan.yearly], name="Revenue", marker_color=PALETTE[0])
    fig.add_bar(x=ys, y=[y.opex + y.cogs for y in plan.yearly], name="Total costs", marker_color=PALETTE[4])
    fig.add_bar(x=ys, y=[y.net_profit for y in plan.yearly], name="Net profit", marker_color=PALETTE[2])
    fig.update_layout(barmode="group")
    return _layout(fig, "3-year summary (estimates)")


def risk_matrix(rk):
    fig = go.Figure()
    for sev, color in SEV_COLORS.items():
        pts = [r for r in rk.risks if r.severity == sev]
        if pts:
            fig.add_scatter(x=[r.probability for r in pts], y=[r.impact for r in pts], mode="markers+text", name=sev,
                            text=[r.id for r in pts], textposition="middle center",
                            marker=dict(size=34, color=color, opacity=0.85), hovertext=[r.description for r in pts], hoverinfo="text")
    fig.update_xaxes(range=[0.5, 5.5], title="Probability", dtick=1)
    fig.update_yaxes(range=[0.5, 5.5], title="Impact", dtick=1)
    return _layout(fig, "Risk matrix (probability x impact)", height=400)


def risk_by_category(rk):
    cats: dict = {}
    for r in rk.risks:
        cats.setdefault(r.category.title(), []).append(r.score)
    fig = go.Figure(go.Bar(x=list(cats), y=[sum(v) / len(v) for v in cats.values()], marker_color=PALETTE[5]))
    fig.update_yaxes(title="Average risk score (max 25)", range=[0, 25])
    return _layout(fig, "Average risk score by category", height=400)


def channel_pie(growth):
    fig = go.Figure(go.Pie(labels=[c.name for c in growth.marketing_channels], values=[c.budget_pct for c in growth.marketing_channels],
                           hole=0.5, marker=dict(colors=PALETTE)))
    return _layout(fig, "Marketing budget allocation")


def revenue_mix_pie(bm):
    fig = go.Figure(go.Pie(labels=[r.name for r in bm.revenue_streams], values=[r.share_pct for r in bm.revenue_streams],
                           hole=0.5, marker=dict(colors=PALETTE)))
    return _layout(fig, "Revenue stream mix")


def use_of_funds_pie(inv):
    fig = go.Figure(go.Pie(labels=list(inv.use_of_funds), values=list(inv.use_of_funds.values()), hole=0.5, marker=dict(colors=PALETTE)))
    return _layout(fig, "Use of funds")


def score_radar(inv):
    labels, vals = list(inv.score_breakdown), list(inv.score_breakdown.values())
    fig = go.Figure(go.Scatterpolar(r=vals + vals[:1], theta=labels + labels[:1], fill="toself", line=dict(color=PALETTE[0])))
    fig.update_layout(polar=dict(radialaxis=dict(range=[0, 100], visible=True)), showlegend=False)
    return _layout(fig, "Score breakdown", height=380)
