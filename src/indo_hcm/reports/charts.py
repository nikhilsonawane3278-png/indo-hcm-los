"""Plotly figures for Chapter 6 results, shared by the Streamlit page (interactive) and the PDF
report (static PNG). Plots stored values only; computes no traffic quantity.

Colours: categorical slots 1-3 of the reference palette for the three delay terms; the printed
LOS bands are a recessive grey ramp (light = better) so they never compete with the data.
"""

from __future__ import annotations

from typing import Any

import plotly.graph_objects as go
import plotly.io as pio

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


def figures(data: dict[str, Any]) -> dict[str, go.Figure]:
    """Both Chapter 6 figures from chart data (services.trace_service.chart_data)."""
    out = {}
    if data["breakdown_available"]:
        out["delay"] = delay_breakdown(data)
    out["vc"] = x_vs_capacity(data)
    return out


def to_png(fig: go.Figure, width: int = 1000, height: int = 520, scale: float = 2.0) -> bytes:
    """Static PNG through Plotly's image export (kaleido, which drives a headless Chrome/Chromium).
    Raises if export is not available; the caller records that in the report."""
    return pio.to_image(fig, format="png", width=width, height=height, scale=scale)


# --------------------------------------------------------------------------- Chapter 8 (unsignalized)
def vc_by_movement(data: dict[str, Any]) -> go.Figure:
    """v/c of each analysed movement (Table 8.9 is a v/c table) with the printed bands shaded."""
    moves, table = data["movements"], data["vc_bands"]
    labels = [m["label"] for m in moves]
    fig = go.Figure()
    fig.add_bar(x=labels, y=[m["x"] for m in moves], name="v/c", marker={"color": POINT},
                text=[f"{m['x']:.2f} ({m['los']})" for m in moves], textposition="outside",
                textfont={"color": TEXT}, customdata=[[m["v"], m["capacity"]] for m in moves], showlegend=False,
                hovertemplate="%{x}<br>v: %{customdata[0]:.0f} PCU/h<br>c: %{customdata[1]:.0f} PCU/h<br>"
                              "v/c: %{y:.3f}<extra></extra>")
    top = _top([m["x"] for m in moves], table)
    _add_bands(fig, table, top)
    fig.update_layout(bargap=0.5)
    fig.update_yaxes(range=[0, top])
    return _layout(fig, "Volume to capacity ratio by movement, with Table 8.9 LOS bands", "Movement", "v/c")


def demand_vs_capacity(data: dict[str, Any]) -> go.Figure:
    """Demand v and capacity c of each analysed movement, side by side on one PCU/h axis."""
    moves = data["movements"]
    labels = [m["label"] for m in moves]
    fig = go.Figure()
    for colour, key, name in ((SERIES[0], "v", "Demand v"), (SERIES[1], "capacity", "Capacity c (Eq. 8.14)")):
        fig.add_bar(x=labels, y=[m[key] for m in moves], name=name, marker={"color": colour},
                    hovertemplate=f"%{{x}}<br>{name}: %{{y:.0f}} PCU/h<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08)
    fig.update_traces(selector={"type": "bar"}, marker_line={"color": "white", "width": 2})
    return _layout(fig, "Demand and capacity by movement", "Movement", "PCU/h")


def figures_ch08(data: dict[str, Any]) -> dict[str, go.Figure]:
    """Both Chapter 8 figures from chart data (services.unsignalized.chart_data)."""
    if not data["movements"]:
        return {}
    return {"vc": vc_by_movement(data), "capacity": demand_vs_capacity(data)}


# --------------------------------------------------------------------------- later chapters (generic series)
def series_figure(c: dict[str, Any]) -> go.Figure:
    """One stored chart series (services.facilities.chart_data) with its printed bands, if any."""
    fig = go.Figure()
    labels = list(c["labels"])
    if c.get("second_values"):
        for colour, vals, name in ((SERIES[0], c["values"], c.get("first_name") or c["y_label"]),
                                   (SERIES[1], c["second_values"], c.get("second_name") or "")):
            fig.add_bar(x=labels, y=list(vals), name=name, marker={"color": colour},
                        hovertemplate=f"%{{x}}<br>{name}: %{{y:.3g}}<extra></extra>")
        fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08)
        fig.update_traces(selector={"type": "bar"}, marker_line={"color": "white", "width": 2})
        return _layout(fig, c["title"], c["x_label"], c["y_label"])
    fig.add_bar(x=labels, y=list(c["values"]), marker={"color": POINT}, showlegend=False,
                text=[format(v, ".3g") for v in c["values"]], textposition="outside", textfont={"color": TEXT},
                hovertemplate=f"%{{x}}<br>{c['y_label']}: %{{y:.4g}}<extra></extra>")
    fig.update_layout(bargap=0.6)
    if c.get("bands"):
        top = _top(list(c["values"]), c["bands"])
        _add_bands(fig, c["bands"], top)
        fig.update_yaxes(range=[0, top])
    return _layout(fig, c["title"], c["x_label"], c["y_label"])


def figures_generic(series: list[dict[str, Any]]) -> dict[str, go.Figure]:
    return {c["key"]: series_figure(c) for c in series}
