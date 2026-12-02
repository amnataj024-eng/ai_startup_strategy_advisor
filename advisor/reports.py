"""Report generation: JSON, DOCX (python-docx) and PDF (ReportLab) from one shared block model."""
import io
from xml.sax.saxutils import escape

from .models import AdvisorState


def money(x) -> str:
    x = float(x or 0)
    a = abs(x)
    if a >= 1e12:
        return f"${x / 1e12:,.2f}T"
    if a >= 1e9:
        return f"${x / 1e9:,.2f}B"
    if a >= 1e6:
        return f"${x / 1e6:,.2f}M"
    return f"${x:,.0f}"


def _clean(text) -> str:
    """Make text safe for the built-in PDF fonts (cp1252)."""
    t = str(text if text is not None else "")
    for a, b in {"\u2248": "~", "\u2192": "->", "\u2265": ">=", "\u2264": "<=", "\u2713": "v", "\u2022": "-"}.items():
        t = t.replace(a, b)
    return t.encode("cp1252", "replace").decode("cp1252")


def to_json(state: AdvisorState) -> str:
    return state.model_dump_json(indent=2)


def build_blocks(state: AdvisorState) -> list:
    """Convert the state into renderer-agnostic blocks: (kind, ...)."""
    s = state.startup
    b = [("title", f"{s.name} - Startup Strategy Report"),
         ("p", f"Generated {state.created_at} | Mode: {'AI (Groq)' if state.mode == 'ai' else 'DEMO (rule-based)'} | "
               f"Stage: {s.stage} | Location: {s.location}"),
         ("note", "All market and financial figures are estimates based on stated assumptions. They are not verified data or guarantees.")]
    inv, idea, mk, comp, bm, fin, rk, gr = (state.investor, state.idea, state.market, state.competitors,
                                           state.business_model, state.financial, state.risk, state.growth)
    if inv:
        b += [("h1", "1. Executive Summary"), ("p", inv.executive_summary),
              ("table", ["Metric", "Value"], [["Overall score", f"{inv.overall_score:.0f} / 100"], ["Recommendation", inv.recommendation],
                                               ["Funding ask (estimate)", money(inv.funding_ask)]], None),
              ("table", ["Score component", "Score"], [[k, f"{v:.0f}"] for k, v in inv.score_breakdown.items()], None),
              ("h2", "Investment thesis"), ("p", inv.investment_thesis), ("h2", "Highlights"), ("bullets", inv.highlights),
              ("h2", "Verdict"), ("p", inv.verdict)]
    if idea:
        b += [("h1", "2. Startup Idea Analysis"), ("p", idea.summary),
              ("table", ["Item", "Detail"], [["Industry", idea.industry], ["Idea score", f"{idea.idea_score:.0f} / 100"],
                                              ["Uniqueness", f"{idea.uniqueness_score:.1f} / 10"], ["Problem", idea.problem_statement],
                                              ["Solution", idea.proposed_solution], ["Target customer", idea.target_customer_profile]], [1.3, 4.7]),
              ("h2", "Strengths"), ("bullets", idea.strengths), ("h2", "Concerns"), ("bullets", idea.concerns),
              ("h2", "Assumptions to validate"), ("bullets", idea.assumptions_to_validate)]
    if mk:
        b += [("h1", "3. Market Research"), ("p", mk.overview), ("note", mk.disclaimer),
              ("table", ["Measure", "Estimate"], [["TAM", money(mk.tam)], ["SAM", money(mk.sam)], ["SOM", money(mk.som)],
                                                  ["Assumed growth", f"{mk.growth_rate_pct:.1f}% / year"], ["Research confidence", mk.confidence.title()]], None),
              ("h2", "Demand analysis"), ("p", mk.demand_analysis), ("h2", "Trends"), ("bullets", mk.trends),
              ("h2", "Opportunities"), ("bullets", mk.opportunities), ("h2", "Research gaps"), ("bullets", mk.research_gaps),
              ("table", ["Data point", "Value", "Basis"], [[d.label, d.value, d.basis] for d in mk.data_points], [1.5, 2.5, 2.0])]
    if comp:
        b += [("h1", "4. Competitor Analysis"),
              ("table", ["Competitor", "Type", "Pricing", "Threat (1-5)"], [[c.name, c.type, c.pricing, str(c.threat_level)] for c in comp.competitors], [2.6, 0.9, 1.9, 0.9]),
              ("h2", "Positioning"), ("p", comp.positioning), ("h2", "Differentiation strategy"), ("p", comp.differentiation_strategy),
              ("h2", "Competitive advantages"), ("bullets", comp.competitive_advantages),
              ("h2", "SWOT - Strengths"), ("bullets", comp.swot.strengths), ("h2", "SWOT - Weaknesses"), ("bullets", comp.swot.weaknesses),
              ("h2", "SWOT - Opportunities"), ("bullets", comp.swot.opportunities), ("h2", "SWOT - Threats"), ("bullets", comp.swot.threats)]
    if bm:
        b += [("h1", "5. Business Model"), ("p", f"Model: {bm.model_type}. {bm.pricing_strategy}"),
              ("table", ["Revenue stream", "Description", "Share"], [[r.name, r.description, f"{r.share_pct:.0f}%"] for r in bm.revenue_streams], [1.8, 3.4, 0.8]),
              ("table", ["Tier", "Monthly price", "Features"], [[t.name, f"${t.price_monthly:,.2f}", ", ".join(t.features)] for t in bm.price_tiers], [1.0, 1.2, 3.8]),
              ("h2", "Customer segments"), ("bullets", bm.customer_segments), ("h2", "Acquisition channels"), ("bullets", bm.acquisition_channels),
              ("h2", "Retention strategy"), ("p", bm.retention_strategy), ("h2", "Key partnerships"), ("bullets", bm.key_partnerships),
              ("h2", "Cost structure"), ("bullets", bm.cost_structure),
              ("h2", "Business Model Canvas"), ("table", ["Block", "Content"], [[k, "; ".join(v)] for k, v in bm.canvas.items()], [1.6, 4.4])]
    if fin:
        a = fin.assumptions
        be = f"Month {fin.break_even_month}" if fin.break_even_month else "Not within 36 months"
        b += [("h1", "6. Financial Plan (Estimates)"),
              ("table", ["Metric", "Estimate"], [["Start-up investment", money(fin.startup_investment)], ["Monthly operating cost (month 1)", money(fin.monthly_operating_cost)],
                                                 ["Funding required (incl. 20% buffer)", money(fin.funding_required)], ["Break-even month", be],
                                                 ["Break-even customers", f"{fin.break_even_customers:,.0f}" if fin.break_even_customers else "n/a"],
                                                 ["LTV : CAC", f"{fin.ltv_cac_ratio:.1f}"], ["Year-3 gross margin", f"{fin.gross_margin_pct:.0f}%"],
                                                 ["Year-3 net margin", f"{fin.net_margin_pct:.0f}%"],
                                                 ["Feasibility score", f"{fin.feasibility_score:.0f} / 100 ({fin.feasibility_label})"]], None),
              ("h2", "3-year projection"),
              ("table", ["Year", "Revenue", "Gross profit", "Opex", "Net profit", "Customers", "Ending cash"],
               [[f"Year {y.year}", money(y.revenue), money(y.gross_profit), money(y.opex), money(y.net_profit), f"{y.ending_customers:,.0f}", money(y.ending_cash)] for y in fin.yearly], None),
              ("h2", "Key assumptions"),
              ("table", ["Assumption", "Value"], [["Price / customer / month", f"${a.price_per_customer_monthly:,.2f}"], ["Initial customers", f"{a.initial_customers:,.0f}"],
                                                  ["New customers in month 1", f"{a.base_new_customers_monthly:,.1f}"], ["Acquisition growth / month", f"{a.monthly_growth_pct:.1f}%"],
                                                  ["Monthly churn", f"{a.monthly_churn_pct:.1f}%"], ["COGS", f"{a.cogs_pct:.0f}% of revenue"],
                                                  ["Marketing", f"{a.marketing_pct_of_revenue:.0f}% of revenue + ${a.marketing_base_monthly:,.0f}/mo"],
                                                  ["Tax rate", f"{a.tax_rate_pct:.0f}%"], ["Customer acquisition cost", f"${a.customer_acquisition_cost:,.0f}"]], None),
              ("h2", "Start-up costs"), ("table", ["Item", "Cost"], [[k, money(v)] for k, v in a.startup_costs.items()], None),
              ("h2", "Monthly fixed costs"), ("table", ["Item", "Cost / month"], [[k, money(v)] for k, v in a.monthly_fixed_costs.items()], None),
              ("note", " ".join(fin.notes))]
    if rk:
        b += [("h1", "7. Risk Assessment"), ("p", rk.summary),
              ("table", ["ID", "Category", "Risk", "P", "I", "Score", "Severity", "Mitigation"],
               [[r.id, r.category, r.description, str(r.probability), str(r.impact), str(r.score), r.severity, r.mitigation] for r in rk.risks],
               [0.35, 0.8, 1.8, 0.25, 0.25, 0.45, 0.65, 1.8])]
    if gr:
        b += [("h1", "8. Growth and Execution Strategy"),
              ("table", ["Phase", "Timeframe", "Goals"], [[p.phase, p.timeframe, "; ".join(p.goals)] for p in gr.launch_roadmap], [1.0, 1.1, 3.9]),
              ("h2", "30-day action plan"), ("table", ["Period", "Focus", "Actions"], [[w.period, w.focus, "; ".join(w.actions)] for w in gr.plan_30_days], [0.9, 1.3, 3.8]),
              ("h2", "90-day roadmap"), ("table", ["When", "Milestone", "Success metric"], [[m.timeframe, m.milestone, m.success_metric] for m in gr.roadmap_90_days], [0.9, 2.2, 2.9]),
              ("h2", "Marketing strategy"), ("p", gr.marketing_strategy),
              ("table", ["Channel", "Priority", "Budget", "Tactic"], [[c.name, c.priority, f"{c.budget_pct:.0f}%", c.tactic] for c in gr.marketing_channels], [1.8, 0.8, 0.7, 2.7]),
              ("h2", "Customer acquisition plan"), ("bullets", gr.acquisition_plan), ("h2", "Growth strategy"), ("p", gr.growth_strategy),
              ("h2", "Scaling strategy"), ("bullets", gr.scaling_strategy),
              ("table", ["KPI", "Target", "Frequency"], [[k.name, k.target, k.frequency] for k in gr.kpis], [2.0, 2.8, 1.2])]
    if inv:
        b += [("h1", "9. Investor Brief"),
              ("table", ["Use of funds", "Share"], [[k, f"{v:.0f}%"] for k, v in inv.use_of_funds.items()], None),
              ("h2", "Key risks"), ("bullets", inv.key_risks), ("h2", "Traction milestones"), ("bullets", inv.traction_milestones),
              ("h2", "Next steps"), ("bullets", inv.next_steps), ("h2", "Pitch outline"), ("bullets", inv.pitch_outline)]
    b.append(("note", "Disclaimer: this report is an AI-assisted planning aid for educational and exploratory use. It is not financial, legal or investment advice."))
    return b


# --------------------------------------------------------------------------- #
# DOCX
# --------------------------------------------------------------------------- #
def to_docx(state: AdvisorState) -> bytes:
    from docx import Document
    from docx.shared import Pt, RGBColor

    doc = Document()
    doc.styles["Normal"].font.name = "Calibri"
    doc.styles["Normal"].font.size = Pt(10.5)
    for kind, *rest in build_blocks(state):
        if kind == "title":
            doc.add_heading(str(rest[0]), 0)
        elif kind == "h1":
            doc.add_heading(str(rest[0]), 1)
        elif kind == "h2":
            doc.add_heading(str(rest[0]), 2)
        elif kind == "p":
            doc.add_paragraph(str(rest[0]))
        elif kind == "note":
            run = doc.add_paragraph().add_run(str(rest[0]))
            run.italic = True
            run.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        elif kind == "bullets":
            for item in rest[0]:
                doc.add_paragraph(str(item), style="List Bullet")
        elif kind == "table":
            header, rows = rest[0], rest[1]
            t = doc.add_table(rows=1, cols=len(header))
            t.style = "Light Grid Accent 1"
            for i, h in enumerate(header):
                t.rows[0].cells[i].text = str(h)
            for row in rows:
                cells = t.add_row().cells
                for i, v in enumerate(row):
                    cells[i].text = str(v)
            doc.add_paragraph()
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #
def to_pdf(state: AdvisorState) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    accent = colors.HexColor("#4F46E5")
    base = getSampleStyleSheet()
    st = {
        "title": ParagraphStyle("t", parent=base["Title"], textColor=accent, fontSize=22, leading=26),
        "h1": ParagraphStyle("h1", parent=base["Heading1"], textColor=accent, fontSize=15, spaceBefore=14),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], textColor=colors.HexColor("#1E293B"), fontSize=11.5, spaceBefore=8),
        "p": ParagraphStyle("p", parent=base["BodyText"], fontSize=9.5, leading=13),
        "note": ParagraphStyle("n", parent=base["BodyText"], fontSize=8.5, leading=11, textColor=colors.HexColor("#64748B"), fontName="Helvetica-Oblique"),
        "cell": ParagraphStyle("c", parent=base["BodyText"], fontSize=8, leading=10),
        "head": ParagraphStyle("hd", parent=base["BodyText"], fontSize=8, leading=10, textColor=colors.white, fontName="Helvetica-Bold"),
    }
    width = A4[0] - 1.4 * inch
    story = []

    def para(text, style):
        return Paragraph(escape(_clean(text)), style)

    for kind, *rest in build_blocks(state):
        if kind in ("title", "h1", "h2", "p", "note"):
            story.append(para(rest[0], st[kind]))
            story.append(Spacer(1, 4))
        elif kind == "bullets":
            items = [ListItem(para(i, st["p"])) for i in rest[0]] or [ListItem(para("-", st["p"]))]
            story.append(ListFlowable(items, bulletType="bullet", leftIndent=14))
            story.append(Spacer(1, 4))
        elif kind == "table":
            header, rows, weights = rest[0], rest[1], rest[2]
            if not rows:
                continue
            weights = weights or [1.0] * len(header)
            total = float(sum(weights))
            col_w = [width * w / total for w in weights]
            data = [[para(h, st["head"]) for h in header]] + [[para(c, st["cell"]) for c in r] for r in rows]
            t = Table(data, colWidths=col_w, repeatRows=1)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), accent), ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F1F5F9")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
            story.append(t)
            story.append(Spacer(1, 8))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#64748B"))
        canvas.drawString(0.7 * inch, 0.45 * inch, _clean(f"{state.startup.name} - AI Startup Strategy Advisor"))
        canvas.drawRightString(A4[0] - 0.7 * inch, 0.45 * inch, f"Page {doc.page}")
        canvas.restoreState()

    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, leftMargin=0.7 * inch, rightMargin=0.7 * inch, topMargin=0.7 * inch, bottomMargin=0.7 * inch,
                      title=_clean(f"{state.startup.name} Strategy Report"), author="AI Startup Strategy Advisor").build(
        story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
