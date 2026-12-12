"""Visual theme shared by every page: page setup, CSS, page header, section headers, LOS badges and
chart styling. Presentation only: no calculation, no service call, nothing stored."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

BRAND = "Indo-HCM 2017 LOS Calculator"

# LOS A (free flow) to F (breakdown): green -> amber -> red.
LOS_COLORS = {"A": "#15803d", "B": "#4d7c0f", "C": "#a16207", "D": "#c2410c", "E": "#b91c1c", "F": "#7f1d1d"}
LOS_WORDS = {"A": "Free flow", "B": "Reasonably free", "C": "Stable flow", "D": "Approaching unstable",
             "E": "At capacity", "F": "Forced / breakdown"}

CHAPTERS = (
    # (chapter, page file, title, icon, one-line description)
    (2, "02_Two_Lane_Roads", "Two-Lane Roads", "🛣️", "Single, intermediate and two-lane rural roads"),
    (3, "03_Multilane_Highways", "Multilane Highways", "🚗", "Four- and six-lane divided highways"),
    (4, "04_Expressways", "Expressways", "🏎️", "Access-controlled expressway segments"),
    (5, "05_Urban_Roads", "Urban Roads", "🏙️", "Urban arterial and sub-arterial streets"),
    (6, "06_Signalized_Intersections", "Signalized Intersections", "🚦", "Delay-based LOS with full phasing"),
    (7, "07_Roundabouts", "Roundabouts", "🔄", "Entry capacity and v/c of roundabout legs"),
    (8, "08_Unsignalized_Intersections", "Unsignalized Intersections", "🛑", "Two-way stop and uncontrolled junctions"),
    (9, "09_Pedestrian_Facilities", "Pedestrian Facilities", "🚶", "Sidewalks, stairways and crosswalks"),
    (10, "10_Travel_Time_Reliability", "Travel Time Reliability", "⏱️", "Reliability indices from field data"),
)

_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

:root {
  --ih-navy: #0b2545;
  --ih-blue: #1d4ed8;
  --ih-sky: #e8f0fe;
  --ih-saffron: #f59e0b;
  --ih-ink: #0f172a;
  --ih-muted: #64748b;
  --ih-line: #e2e8f0;
  --ih-card: #ffffff;
  --ih-bg: #f5f7fb;
  --ih-radius: 14px;
  --ih-shadow: 0 1px 2px rgba(15,23,42,.04), 0 4px 16px rgba(15,23,42,.06);
}

html, body, [class*="css"], .stApp, .stMarkdown, button, input, select, textarea {
  font-family: 'Inter', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}
code, pre, .stCode, kbd { font-family: 'JetBrains Mono', ui-monospace, Consolas, monospace !important; }

.stApp { background: var(--ih-bg); }
.block-container { padding-top: 2rem !important; padding-bottom: 4rem !important; max-width: 1320px; }
header[data-testid="stHeader"] { background: rgba(245,247,251,.75); backdrop-filter: blur(8px); }

/* Headings */
h1 { font-weight: 800 !important; letter-spacing: -.02em; color: var(--ih-ink) !important; }
h2, h3 { font-weight: 700 !important; letter-spacing: -.01em; color: var(--ih-ink) !important; }
h4 { font-weight: 600 !important; color: var(--ih-navy) !important; }
[data-testid="stCaptionContainer"] { color: var(--ih-muted) !important; }

/* Sidebar */
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #0b2545 0%, #13315c 100%);
  border-right: 0;
}
section[data-testid="stSidebar"] * { color: #e2e8f0; }
section[data-testid="stSidebar"] h1, section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3 { color: #fff !important; font-size: .78rem !important; text-transform: uppercase;
  letter-spacing: .09em; font-weight: 700 !important; opacity: .8; }
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] { border-radius: 10px; margin: 1px 6px; }
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"]:hover { background: rgba(255,255,255,.08); }
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"][aria-current="page"] {
  background: rgba(245,158,11,.18); }
section[data-testid="stSidebar"] [data-testid="stSidebarNavLink"] span { color: #e2e8f0 !important; }
section[data-testid="stSidebar"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] input { background: #ffffff !important; border-color: transparent !important; }
section[data-testid="stSidebar"] [data-baseweb="select"] *,
section[data-testid="stSidebar"] input { color: #0f172a !important; }
section[data-testid="stSidebar"] [data-baseweb="select"] svg { fill: #475569 !important; }
section[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.14); }
section[data-testid="stSidebar"] .stButton button { width: 100%; }
section[data-testid="stSidebar"] .stButton button[kind="secondary"] {
  background: transparent; border: 1px solid rgba(255,255,255,.3); color: #f8fafc; }
section[data-testid="stSidebar"] .stButton button[kind="secondary"]:hover {
  border-color: var(--ih-saffron); color: var(--ih-saffron); }
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color: #94a3b8 !important; }
.ih-brand { display: flex; align-items: center; gap: .65rem; padding: .25rem 0 1rem; margin-bottom: .5rem;
  border-bottom: 1px solid rgba(255,255,255,.12); }
.ih-brand .logo { width: 38px; height: 38px; border-radius: 10px; display: grid; place-items: center;
  background: linear-gradient(135deg, #f59e0b, #f97316); font-weight: 800; color: #0b2545; font-size: .95rem; }
.ih-brand .name { font-weight: 700; color: #fff; line-height: 1.15; font-size: .95rem; }
.ih-brand .sub { font-size: .72rem; color: #94a3b8; }

/* Buttons */
.stButton button, .stDownloadButton button {
  border-radius: 10px !important; font-weight: 600 !important; padding: .5rem 1.1rem !important;
  transition: transform .08s ease, box-shadow .15s ease;
}
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {
  background: linear-gradient(135deg, #1d4ed8, #2563eb) !important; border: 0 !important;
  box-shadow: 0 4px 14px rgba(37,99,235,.28);
}
.stButton button[kind="primary"]:hover { transform: translateY(-1px); box-shadow: 0 6px 18px rgba(37,99,235,.36); }
.stButton button:disabled { box-shadow: none !important; opacity: .55; }

/* Inputs */
[data-baseweb="input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {
  border-radius: 10px !important; background: #ffffff !important; border: 1px solid #d5dde8 !important; }
[data-baseweb="input"] input, [data-baseweb="textarea"] textarea, [data-baseweb="base-input"] {
  background: transparent !important; }
[data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within, [data-baseweb="textarea"]:focus-within {
  border-color: #2563eb !important; box-shadow: 0 0 0 3px rgba(37,99,235,.15); }
.stNumberInput button { background: #f1f5f9 !important; }
.stNumberInput label, .stTextInput label, .stSelectbox label, .stMultiSelect label, .stTextArea label,
.stRadio > label, .stCheckbox label { font-weight: 500 !important; color: #334155 !important; }

/* Cards: bordered containers, expanders, metrics, tables */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
  border-radius: var(--ih-radius) !important; }
div[data-testid="stExpander"] details {
  background: var(--ih-card); border: 1px solid var(--ih-line) !important; border-radius: var(--ih-radius) !important;
  box-shadow: var(--ih-shadow);
}
div[data-testid="stExpander"] summary { font-weight: 600; padding-top: .7rem; padding-bottom: .7rem; }
div[data-testid="stExpander"] summary:hover { color: var(--ih-blue); }
[data-testid="stMetric"] {
  background: var(--ih-card); border: 1px solid var(--ih-line); border-radius: var(--ih-radius);
  padding: 1rem 1.1rem; box-shadow: var(--ih-shadow); border-top: 4px solid var(--ih-blue);
}
[data-testid="stMetricLabel"] p { font-size: .78rem !important; text-transform: uppercase; letter-spacing: .05em;
  color: var(--ih-muted) !important; font-weight: 600 !important; }
[data-testid="stMetricValue"] { font-weight: 800 !important; color: var(--ih-ink) !important; }
[data-testid="stDataFrame"], [data-testid="stDataEditor"], [data-testid="stTable"] {
  border-radius: 12px; overflow: hidden; border: 1px solid var(--ih-line); box-shadow: var(--ih-shadow); }
[data-testid="stAlert"] { border-radius: 12px !important; }
[data-testid="stPlotlyChart"] { background: var(--ih-card); border: 1px solid var(--ih-line);
  border-radius: var(--ih-radius); padding: .5rem; box-shadow: var(--ih-shadow); }
.stMarkdown table { border-collapse: collapse; width: 100%; font-size: .9rem; background: #fff;
  border-radius: 10px; overflow: hidden; }
.stMarkdown th { background: var(--ih-sky); color: var(--ih-navy); font-weight: 600; text-align: left; }
.stMarkdown th, .stMarkdown td { padding: .45rem .7rem; border-bottom: 1px solid var(--ih-line); }

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: .35rem; border-bottom: 1px solid var(--ih-line); flex-wrap: wrap; }
.stTabs [data-baseweb="tab"] { border-radius: 10px 10px 0 0; padding: .55rem 1rem; font-weight: 600; }
.stTabs [aria-selected="true"] { background: var(--ih-card); color: var(--ih-blue) !important; }
.stTabs [data-baseweb="tab-highlight"] { background: var(--ih-blue); height: 3px; }

/* Page header */
.ih-hero { position: relative; overflow: hidden; border-radius: 18px; padding: 1.6rem 1.8rem;
  margin: 0 0 .75rem; color: #fff;
  background: radial-gradient(1200px 300px at 100% 0%, rgba(245,158,11,.30), transparent 60%),
              linear-gradient(120deg, #0b2545 0%, #13315c 55%, #1d4ed8 100%);
  box-shadow: 0 10px 30px rgba(11,37,69,.25); }
.ih-hero::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 6px;
  background: repeating-linear-gradient(90deg, #f59e0b 0 38px, transparent 38px 64px); opacity: .85; }
.ih-hero .kicker { display: inline-flex; align-items: center; gap: .45rem; font-size: .75rem; font-weight: 700;
  letter-spacing: .1em; text-transform: uppercase; color: #fcd34d; }
.ih-hero .icon { font-size: 2.1rem; float: right; opacity: .9; }
.ih-hero p { color: #cbd5e1; margin: .35rem 0 0; max-width: 820px; font-size: .95rem; }
.ih-hero .chips { margin-top: .9rem; display: flex; gap: .45rem; flex-wrap: wrap; }
.ih-chip { display: inline-block; font-size: .74rem; font-weight: 600; padding: .22rem .65rem; border-radius: 999px;
  background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.2); color: #f1f5f9; }

/* Section header */
.ih-section { display: flex; align-items: center; gap: .75rem; margin: 1.8rem 0 .6rem; }
.ih-section .num { flex: none; width: 34px; height: 34px; border-radius: 10px; display: grid; place-items: center;
  background: var(--ih-navy); color: #fff; font-weight: 700; font-size: .9rem; }
.ih-section .txt { font-size: 1.22rem; font-weight: 700; color: var(--ih-ink); line-height: 1.2; }
.ih-section .sub { font-size: .82rem; color: var(--ih-muted); font-weight: 500; }
.ih-section .rule { flex: 1; height: 1px; background: var(--ih-line); margin-left: .25rem; }

/* LOS result banner */
.ih-los { display: flex; align-items: center; gap: 1.2rem; background: var(--ih-card); border: 1px solid var(--ih-line);
  border-radius: 18px; padding: 1.1rem 1.4rem; box-shadow: var(--ih-shadow); margin: .25rem 0 1rem; }
.ih-los .badge { flex: none; width: 84px; height: 84px; border-radius: 20px; display: grid; place-items: center;
  font-size: 2.9rem; font-weight: 800; color: #fff; box-shadow: inset 0 -6px 0 rgba(0,0,0,.15); }
.ih-los .label { font-size: .75rem; text-transform: uppercase; letter-spacing: .08em; font-weight: 700;
  color: var(--ih-muted); }
.ih-los .word { font-size: 1.35rem; font-weight: 800; color: var(--ih-ink); }
.ih-los .detail { font-size: .88rem; color: var(--ih-muted); margin-top: .15rem; }
.ih-scale { display: flex; gap: 4px; margin-left: auto; align-self: center; }
.ih-scale span { width: 30px; height: 30px; border-radius: 8px; display: grid; place-items: center; font-weight: 700;
  font-size: .8rem; color: #fff; opacity: .28; }
.ih-scale span.on { opacity: 1; transform: scale(1.12); box-shadow: 0 3px 10px rgba(0,0,0,.2); }
.ih-pill { display: inline-block; padding: .1rem .55rem; border-radius: 999px; font-weight: 700; color: #fff;
  font-size: .8rem; }

/* Home page chapter cards */
.ih-card { background: var(--ih-card); border: 1px solid var(--ih-line); border-radius: 16px; padding: 1.1rem 1.2rem .4rem;
  box-shadow: var(--ih-shadow); height: 100%; }
.ih-card .top { display: flex; align-items: center; justify-content: space-between; }
.ih-card .ico { font-size: 1.7rem; width: 48px; height: 48px; border-radius: 12px; display: grid; place-items: center;
  background: var(--ih-sky); }
.ih-card .ch { font-size: .72rem; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  color: var(--ih-blue); background: var(--ih-sky); padding: .2rem .55rem; border-radius: 999px; }
.ih-card .t { font-size: 1.05rem; font-weight: 700; color: var(--ih-ink); margin-top: .7rem; }
.ih-card .d { font-size: .85rem; color: var(--ih-muted); margin-top: .15rem; min-height: 2.4em; }
[data-testid="stPageLink"] a { border-radius: 10px; font-weight: 600; }
[data-testid="stPageLink"] a:hover { background: var(--ih-sky); }
.ih-stat { background: var(--ih-card); border: 1px solid var(--ih-line); border-radius: 14px; padding: .9rem 1.1rem;
  box-shadow: var(--ih-shadow); }
.ih-stat .v { font-size: 1.5rem; font-weight: 800; color: var(--ih-navy); }
.ih-stat .k { font-size: .76rem; color: var(--ih-muted); text-transform: uppercase; letter-spacing: .06em;
  font-weight: 600; }
.ih-footer { margin-top: 2.5rem; padding-top: 1rem; border-top: 1px solid var(--ih-line); color: var(--ih-muted);
  font-size: .8rem; }
</style>
"""


def _e(text: Any) -> str:
    return html.escape(str(text))


def setup(page_title: str, icon: str = "🚦") -> None:
    """Page config plus the shared stylesheet and sidebar brand. Call first on every page."""
    st.set_page_config(page_title=page_title, page_icon=icon, layout="wide", initial_sidebar_state="expanded")
    st.markdown(_CSS, unsafe_allow_html=True)
    with st.sidebar:
        st.markdown('<div class="ih-brand"><div class="logo">LOS</div><div><div class="name">Indo-HCM 2017</div>'
                    '<div class="sub">Level of Service Calculator</div></div></div>', unsafe_allow_html=True)


def hero(kicker: str, subtitle: str = "", icon: str = "", chips: tuple[str, ...] = ()) -> None:
    """Coloured banner above the page title (the title itself stays an st.title)."""
    chip_html = "".join(f'<span class="ih-chip">{_e(c)}</span>' for c in chips)
    st.markdown(
        f'<div class="ih-hero"><span class="icon">{_e(icon)}</span><div class="kicker">{_e(kicker)}</div>'
        + (f"<p>{_e(subtitle)}</p>" if subtitle else "")
        + (f'<div class="chips">{chip_html}</div>' if chips else "") + "</div>",
        unsafe_allow_html=True)


def section(num: Any, title: str, sub: str = "") -> None:
    """Numbered section header with a rule."""
    st.markdown(
        f'<div class="ih-section"><div class="num">{_e(num)}</div><div><div class="txt">{_e(title)}</div>'
        + (f'<div class="sub">{_e(sub)}</div>' if sub else "") + '</div><div class="rule"></div></div>',
        unsafe_allow_html=True)


def los_color(los: Any) -> str:
    return LOS_COLORS.get(str(los or "").strip()[:1].upper(), "#64748b")


def los_banner(los: Any, label: str, detail: str = "") -> None:
    """Large LOS badge with the A-F scale. Shows a neutral badge when there is no LOS."""
    code = str(los).strip() if los not in (None, "", "-") else "-"
    letter = code[:1].upper()
    word = LOS_WORDS.get(letter, "Not determined") if code != "-" else "Not determined"
    scale = "".join(f'<span class="{"on" if x == letter else ""}" style="background:{c}">{x}</span>'
                    for x, c in LOS_COLORS.items())
    st.markdown(
        f'<div class="ih-los"><div class="badge" style="background:{los_color(code)}">{_e(code)}</div>'
        f'<div><div class="label">{_e(label)}</div><div class="word">{_e(word)}</div>'
        + (f'<div class="detail">{_e(detail)}</div>' if detail else "")
        + f'</div><div class="ih-scale">{scale}</div></div>', unsafe_allow_html=True)


def style_los_column(df: Any, column: str = "LOS") -> Any:
    """Colour the LOS cells of a dataframe (display only). Returns a Styler, or the frame unchanged."""
    try:
        if column not in df.columns:
            return df
        def show(v: Any) -> str:
            if v is None or (isinstance(v, float) and v != v):
                return "-"
            return format(v, "g") if isinstance(v, float) else str(v)

        return df.style.format(show).map(lambda v: (f"background-color:{los_color(v)};color:white;font-weight:700;"
                                       f"text-align:center" if str(v).strip()[:1].upper() in LOS_COLORS else ""),
                            subset=[column])
    except Exception:  # styling is optional
        return df


def style_fig(fig: Any) -> Any:
    """Apply the app's chart look to a copy of a services figure (shapes and data are left untouched)."""
    try:
        import plotly.graph_objects as go
        f = go.Figure(fig)
        f.update_layout(font=dict(family="Inter, Segoe UI, sans-serif", size=13, color="#0f172a"),
                        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff",
                        margin=dict(l=10, r=10, t=56, b=10), hoverlabel=dict(font_family="Inter"),
                        legend=dict(bgcolor="rgba(255,255,255,.7)"),
                        colorway=["#1d4ed8", "#f59e0b", "#0d9488", "#db2777", "#7c3aed", "#64748b"])
        f.update_xaxes(gridcolor="#eef2f7", zerolinecolor="#e2e8f0", linecolor="#cbd5e1")
        f.update_yaxes(gridcolor="#eef2f7", zerolinecolor="#e2e8f0", linecolor="#cbd5e1")
        return f
    except Exception:
        return fig


def footer(text: str) -> None:
    st.markdown(f'<div class="ih-footer">{_e(text)}</div>', unsafe_allow_html=True)
