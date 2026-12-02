"""Styling and small UI helpers for the Streamlit dashboard."""
import html

import streamlit as st

CSS = """
<style>
.block-container {padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1280px;}
footer {visibility: hidden;}
.hero {background: linear-gradient(120deg, #4F46E5 0%, #7C3AED 55%, #06B6D4 100%); color: #fff; padding: 1.6rem 2rem;
       border-radius: 18px; margin-bottom: 1.2rem; box-shadow: 0 10px 30px rgba(79,70,229,.25);}
.hero h1 {color: #fff; margin: 0 0 .25rem 0; font-size: 2rem; font-weight: 800; letter-spacing: -.5px;}
.hero p {color: rgba(255,255,255,.92); margin: 0; font-size: 1.02rem;}
.card {border: 1px solid rgba(99,102,241,.25); background: rgba(99,102,241,.06); border-radius: 14px; padding: 1rem 1.2rem; margin-bottom: .8rem;}
.card h4 {margin: 0 0 .4rem 0; font-size: .95rem; color: #6366F1; text-transform: uppercase; letter-spacing: .5px;}
.card p, .card li {font-size: .95rem; line-height: 1.5;}
.card ul {margin: 0; padding-left: 1.2rem;}
.card.green {border-color: rgba(16,185,129,.4); background: rgba(16,185,129,.07);} .card.green h4 {color: #059669;}
.card.red {border-color: rgba(239,68,68,.4); background: rgba(239,68,68,.07);} .card.red h4 {color: #DC2626;}
.card.amber {border-color: rgba(245,158,11,.45); background: rgba(245,158,11,.08);} .card.amber h4 {color: #D97706;}
.card.blue {border-color: rgba(6,182,212,.45); background: rgba(6,182,212,.08);} .card.blue h4 {color: #0891B2;}
.stat {border-radius: 14px; padding: .9rem 1.1rem; border: 1px solid rgba(148,163,184,.35); background: rgba(148,163,184,.08); margin-bottom: .6rem;}
.stat .l {font-size: .75rem; text-transform: uppercase; letter-spacing: .6px; opacity: .7;}
.stat .v {font-size: 1.6rem; font-weight: 800; line-height: 1.25;}
.stat .s {font-size: .78rem; opacity: .65;}
.badge {display: inline-block; padding: .15rem .65rem; border-radius: 999px; font-size: .78rem; font-weight: 700; margin-right: .4rem;}
.badge.ok {background: rgba(16,185,129,.18); color: #047857;} .badge.warn {background: rgba(245,158,11,.2); color: #B45309;}
.badge.bad {background: rgba(239,68,68,.18); color: #B91C1C;} .badge.info {background: rgba(99,102,241,.18); color: #4338CA;}
.agent {border-radius: 14px; padding: .8rem 1rem; border: 1px solid rgba(148,163,184,.35); height: 100%;}
.agent b {color: #6366F1;}
.brand {font-size: 1.25rem; font-weight: 800; letter-spacing: -.3px;}
</style>
"""


def inject_css():
    st.markdown(CSS, unsafe_allow_html=True)


def h(text) -> str:
    """HTML-escape text (and neutralise $ so Streamlit never treats it as LaTeX)."""
    return html.escape(str(text if text is not None else "")).replace("$", "&#36;").replace("\n", "<br>")


def md(text) -> str:
    """Escape $ for st.markdown / st.caption."""
    return str(text if text is not None else "").replace("$", "\\$")


def hero(title: str, subtitle: str = ""):
    st.markdown(f'<div class="hero"><h1>{h(title)}</h1><p>{h(subtitle)}</p></div>', unsafe_allow_html=True)


def card(title: str, body: str, kind: str = ""):
    st.markdown(f'<div class="card {kind}"><h4>{h(title)}</h4><p>{h(body)}</p></div>', unsafe_allow_html=True)


def card_list(title: str, items, kind: str = ""):
    lis = "".join(f"<li>{h(i)}</li>" for i in (items or [])) or "<li>-</li>"
    st.markdown(f'<div class="card {kind}"><h4>{h(title)}</h4><ul>{lis}</ul></div>', unsafe_allow_html=True)


def stat(label: str, value: str, sub: str = ""):
    st.markdown(f'<div class="stat"><div class="l">{h(label)}</div><div class="v">{h(value)}</div><div class="s">{h(sub)}</div></div>',
                unsafe_allow_html=True)


def badge(text: str, kind: str = "info") -> str:
    return f'<span class="badge {kind}">{h(text)}</span>'


def show_chart(fig, key=None):
    try:
        st.plotly_chart(fig, width="stretch", key=key)
    except TypeError:  # older Streamlit versions
        st.plotly_chart(fig, use_container_width=True, key=key)


def show_df(df, **kwargs):
    try:
        st.dataframe(df, width="stretch", hide_index=True, **kwargs)
    except TypeError:
        st.dataframe(df, use_container_width=True, hide_index=True, **kwargs)
