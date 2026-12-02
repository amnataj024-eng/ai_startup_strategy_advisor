"""AI Startup Strategy Advisor - Streamlit entry point.  Run:  streamlit run app.py"""
import streamlit as st

from advisor import config, database
from advisor.ui import pages, theme

st.set_page_config(page_title=config.APP_NAME, page_icon="🚀", layout="wide", initial_sidebar_state="expanded")
theme.inject_css()

try:
    database.init_db()
except Exception as exc:  # never crash the UI because of storage problems
    st.sidebar.warning(f"Database unavailable: {exc}")

st.session_state.setdefault("nav", pages.P_HOME)

with st.sidebar:
    st.markdown(f'<div class="brand">🚀 {config.APP_NAME}</div>', unsafe_allow_html=True)
    st.caption("Multi-agent strategy for founders")
    choice = st.radio("Navigate", list(pages.PAGES), key="nav", label_visibility="collapsed")

    st.divider()
    st.markdown("**AI settings**")
    st.checkbox("Force DEMO mode", key="force_demo", help="Use deterministic rule-based agents (no API calls).")
    st.text_input("Groq API key (session only)", type="password", key="api_key",
                  placeholder="Optional - or set GROQ_API_KEY in .env")
    st.text_input("Model", value=config.DEFAULT_MODEL, key="model")
    llm = pages.make_llm()
    if llm:
        st.markdown(theme.badge("AI mode ready", "ok"), unsafe_allow_html=True)
        if st.button("Test connection"):
            ok, msg = llm.test_connection()
            (st.success if ok else st.error)(msg[:200])
    else:
        st.markdown(theme.badge("DEMO mode", "warn"), unsafe_allow_html=True)
        st.caption("Everything works without an API key.")

    state = st.session_state.get("state")
    if state:
        st.divider()
        st.caption("Active project")
        st.markdown(f"**{theme.md(state.startup.name)}**")

pages.PAGES[choice]()
