"""Step F: Plotly charts for Chapter 6 results. Plots stored values only; computes no traffic quantity.

Colours: categorical slots 1-3 of the reference palette for the three delay terms; the printed
LOS bands are a recessive grey ramp (light = better) so they never compete with the data.
"""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import streamlit as st

from indo_hcm.services import trace_service

SERIES = ("#257de0", "#f47230", "#00b894")  # 0.9 d1, d2, d3
POINT = "#257de0"
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BAND_OPACITY = (0.03, 0.07, 0.11, 0.15, 0.19, 0.23)  # LOS A..F, grey
HEADROOM = 1.15  # axis space above the tallest mark or last printed boundary (layout only)


def _layout(fig: go.Figure, title: str, xtitle: str, ytitle: str) -> go.Figure:
    fig.update_layout(title={"text": title, "font": {"size": 15, "color": TEXT}}, plot_bgcolor="white",
                      paper_bgcolor="white", font={"color": TEXT}, margin={"l": 60, "r": 70, "t": 60, "b": 60},
                      legend={"orientation": "h", "y": -0.2, "traceorder": "normal"}, hoverlabel={"bgcolor": "white"})
    fig.update_xaxes(title=xtitle, gridcolor=GRID, linecolor=MUTED)
    fig.update_yaxes(title=ytitle, gridcolor=GRID, linecolor=MUTED, rangemode="tozero")
    return fig


def _add_bands(fig: go.Figure, table: dict[str, Any], top: float) -> None:
    """Shade each printed band from its printed lower to upper value. Gaps between printed bands
    (Table 6.8) stay unshaded, so the reader sees them; S6 decides how a value in a gap is classed."""
    for n, b in enumerate(table["bands"]):
        lo = 0.0 if b["lower"] is None else b["lower"]
        hi = top if b["upper"] is None else b["upper"]
        fig.add_hrect(y0=lo, y1=hi, fillcolor="black", opacity=BAND_OPACITY[n], line_width=0, layer="below")
        fig.add_annotation(x=1.0, xref="paper", xanchor="left", y=(lo + hi) / 2, text=f" LOS {b['label']}",
                           showarrow=False, font={"size": 11, "color": MUTED})


def _top(values: list[float], table: dict[str, Any]) -> float:
    last = max(b["upper"] if b["upper"] is not None else b["lower"] for b in table["bands"])
    return max(max(values, default=0.0), last) * HEADROOM


def delay_breakdown(data: dict[str, Any]) -> go.Figure:
    groups, table = data["groups"], data["delay_bands"]
    labels = [g["label"] for g in groups]
    fig = go.Figure()
    for colour, (key, name) in zip(SERIES, (("d1_adjusted", "0.9 d1 (uniform)"), ("d2", "d2 (incremental)"),
                                            ("d3", "d3 (initial queue)"))):
        fig.add_bar(x=labels, y=[g[key] for g in groups], name=name, marker={"color": colour},
                    hovertemplate=f"%{{x}}<br>{name}: %{{y:.1f}} s/PCU<extra></extra>")
    fig.add_scatter(x=labels, y=[g["delay"] for g in groups], mode="text", showlegend=False,
                    text=[f"{g['delay']:.1f} ({g['los_delay']})" for g in groups], textposition="top center",
                    hovertemplate="%{x}<br>Control delay d: %{y:.1f} s/PCU<extra></extra>",
                    textfont={"color": TEXT})
    top = _top([g["delay"] for g in groups], table)
    _add_bands(fig, table, top)
    fig.update_layout(barmode="stack", bargap=0.45)
    fig.update_traces(selector={"type": "bar"}, marker_line={"color": "white", "width": 2})
    fig.update_yaxes(range=[0, top])
    return _layout(fig, "Control delay by movement group (Eq. 6.9: d = 0.9 d1 + d2 + d3)", "Movement group",
                   "Delay (s/PCU)")


def x_vs_capacity(data: dict[str, Any]) -> go.Figure:
    groups, table = data["groups"], data["vc_bands"]
    fig = go.Figure()
    fig.add_scatter(x=[g["capacity"] for g in groups], y=[g["x"] for g in groups], mode="markers+text",
                    text=[g["label"] for g in groups], textposition="top center", name="Movement group",
                    marker={"size": 11, "color": POINT, "line": {"color": "white", "width": 2}},
                    customdata=[[g["v"], g["los_vc_guide"]] for g in groups], showlegend=False,
                    hovertemplate="%{text}<br>c: %{x:.0f} PCU/h<br>v: %{customdata[0]:.0f} PCU/h<br>"
                                  "X = v/c: %{y:.3f}<br>Table 6.8 guide: LOS %{customdata[1]}<extra></extra>")
    top = _top([g["x"] for g in groups], table)
    _add_bands(fig, table, top)
    fig.update_yaxes(range=[0, top])
    fig.update_xaxes(rangemode="tozero")
    return _layout(fig, "Degree of saturation X against capacity, with Table 6.8 guide bands",
                   "Capacity c (PCU/h)", "Degree of saturation X = v/c")


def show(outputs: dict[str, Any], key: str = "charts") -> None:
    data = trace_service.chart_data(outputs)
    st.subheader("Charts")
    if data["breakdown_available"]:
        st.plotly_chart(delay_breakdown(data), key=f"{key}_delay", width="stretch")
        t = data["delay_bands"]
        st.caption(f"Bands: {t['table']} ({t['source']}), printed without inequality signs for A to E; a value on "
                   f"a boundary takes the {data['settings_used'].get('S6', 'los_boundary=worse').split('=')[1]} "
                   "LOS (S6, E6-11). Labels show d and its LOS.")
    else:
        st.info("This analysis was saved before the delay terms were stored separately. Calculate it again to "
                "see the delay breakdown.", icon="ℹ️")
    st.plotly_chart(x_vs_capacity(data), key=f"{key}_vc", width="stretch")
    t = data["vc_bands"]
    st.caption(f"Bands: {t['table']} ({t['source']}). The manual gives this table 'as a guide' with no one-to-one "
               "correspondence to Table 6.7; X above 1 is read as a demand-capacity ratio (Table 6.8 footnote). "
               "Unshaded strips are gaps between printed bands (S6).")
