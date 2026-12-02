"""Headless Streamlit test: every one of the 10 pages renders in DEMO mode."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from advisor.ui import pages

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
ANALYSIS_PAGES = [pages.P_IDEA, pages.P_MARKET, pages.P_COMP, pages.P_BM, pages.P_FIN, pages.P_RISK, pages.P_GROWTH, pages.P_INV]


@pytest.fixture
def app():
    return AppTest.from_file(APP_PATH, default_timeout=90).run()


def test_there_are_ten_pages():
    assert len(pages.PAGES) == 10


def test_home_loads_in_demo_mode(app):
    assert not app.exception
    assert any("DEMO" in m.value for m in app.sidebar.markdown)


def test_analysis_pages_prompt_when_no_project(app):
    for p in ANALYSIS_PAGES:
        app.session_state["nav"] = p
        app.run()
        assert not app.exception, p
        assert any("No analysis loaded" in m.value for m in app.markdown), p


def test_validation_error_on_empty_form(app):
    app.session_state["nav"] = pages.P_NEW
    app.run()
    next(b for b in app.button if b.label == "Run multi-agent analysis").click().run()
    assert not app.exception and any("at least 10" in e.value for e in app.error)


def test_full_flow_renders_every_page(app):
    app.session_state["nav"] = pages.P_NEW
    app.run()
    app.selectbox(key="sample").select("EduPath - AI study planner").run()
    next(b for b in app.button if b.label == "Run multi-agent analysis").click().run()
    assert not app.exception and any("Analysis complete" in s.value for s in app.success)
    assert app.session_state["state"].is_complete and app.session_state["project_id"]
    for p in ANALYSIS_PAGES + [pages.P_HOME]:
        app.session_state["nav"] = p
        app.run()
        assert not app.exception, p
    # saved project is listed on Home
    assert any("EduPath" in m.value for m in app.markdown)
