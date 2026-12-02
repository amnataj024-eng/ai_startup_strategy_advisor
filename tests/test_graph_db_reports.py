import io
import json

import pytest
from docx import Document

from advisor import database, reports
from advisor.graph import AGENT_ORDER, build_graph, node_name, run_analysis
from advisor.models import AdvisorState, StartupInput


@pytest.fixture
def state(startup):
    return run_analysis(startup)


# ---------------------------------------------------------------- LangGraph orchestration
def test_graph_has_a_node_per_agent():
    g = build_graph().get_graph()
    assert {node_name(k) for k in AGENT_ORDER} <= set(g.nodes)


def test_progress_callback_and_execution_order(startup):
    steps = []
    run_analysis(startup, None, lambda key, done, total: steps.append((key, done, total)))
    keys = [k for k, _, _ in steps]
    assert [d for _, d, _ in steps] == list(range(1, 9)) and all(t == 8 for _, _, t in steps)
    pos = {k: keys.index(k) for k in AGENT_ORDER}
    assert keys[0] == "idea" and keys[-1] == "investor"
    assert pos["business_model"] > max(pos["market"], pos["competitors"])        # join after parallel branch
    assert pos["financial"] > pos["business_model"]
    assert pos["investor"] > max(pos["risk"], pos["growth"]) > pos["financial"]


def test_run_is_deterministic_in_demo_mode(startup):
    a, b = run_analysis(startup), run_analysis(startup)
    assert a.investor.overall_score == b.investor.overall_score
    assert a.financial.model_dump() == b.financial.model_dump()


def test_log_collects_every_agent_from_parallel_branches(state):
    assert len(state.log) == 8 and len(set(state.log)) == 8


# ---------------------------------------------------------------- SQLite
def test_database_crud(state, tmp_path):
    db = tmp_path / "crud.db"
    database.init_db(db)
    assert database.list_projects(db) == []
    pid = database.save_project(state, db)
    rows = database.list_projects(db)
    assert len(rows) == 1 and rows[0]["name"] == "EduPath" and rows[0]["overall_score"] == state.investor.overall_score
    loaded = database.load_project(pid, db)
    assert loaded.model_dump() == state.model_dump() and loaded.is_complete

    state.startup = state.startup.model_copy(update={"name": "Renamed"})
    assert database.save_project(state, db, project_id=pid) == pid
    assert len(database.list_projects(db)) == 1 and database.list_projects(db)[0]["name"] == "Renamed"

    assert database.delete_project(pid, db) is True and database.delete_project(pid, db) is False
    assert database.load_project(pid, db) is None


def test_database_update_of_missing_id_inserts(state, tmp_path):
    db = tmp_path / "x.db"
    assert database.save_project(state, db, project_id=999) >= 1 and len(database.list_projects(db)) == 1


def test_database_default_path_is_created(state):
    pid = database.save_project(state)            # uses isolated config.DB_PATH from conftest
    assert database.load_project(pid).startup.name == "EduPath"


def test_projects_listed_newest_first(state, tmp_path):
    db = tmp_path / "o.db"
    a = database.save_project(state, db)
    b = database.save_project(state, db)
    assert [p["id"] for p in database.list_projects(db)] == [b, a]


# ---------------------------------------------------------------- Reports
def test_json_report_roundtrip(state):
    data = json.loads(reports.to_json(state))
    assert data["startup"]["name"] == "EduPath" and data["investor"]["overall_score"] == state.investor.overall_score
    assert AdvisorState.model_validate(data).is_complete


def test_pdf_report(state):
    pdf = reports.to_pdf(state)
    assert pdf[:5] == b"%PDF-" and len(pdf) > 10_000 and pdf.rstrip().endswith(b"%%EOF")


def test_docx_report_content(state):
    doc = Document(io.BytesIO(reports.to_docx(state)))
    text = "\n".join(p.text for p in doc.paragraphs)
    assert "EduPath - Startup Strategy Report" in text and "Executive Summary" in text and "not financial, legal or investment advice" in text
    assert len(doc.tables) >= 15
    headings = [p.text for p in doc.paragraphs if p.style.name.startswith("Heading")]
    assert any("Risk Assessment" in h for h in headings) and any("Financial Plan" in h for h in headings)


def test_reports_survive_special_characters():
    s = run_analysis(StartupInput(name="Café <Ünï> & Co ≈ ✓ 日本", idea="An app for students that handles <b>markup</b> & unicode ≥ everything $$$."))
    assert reports.to_pdf(s)[:5] == b"%PDF-" and reports.to_docx(s)[:2] == b"PK"


def test_partial_state_reports_do_not_crash(startup):
    partial = AdvisorState(startup=startup)
    assert reports.to_pdf(partial)[:5] == b"%PDF-" and reports.to_docx(partial)[:2] == b"PK"


def test_money_formatting():
    assert [reports.money(x) for x in (0, 950, 12345, 2.5e6, 3.2e9, 4e12)] == ["$0", "$950", "$12,345", "$2.50M", "$3.20B", "$4.00T"]
