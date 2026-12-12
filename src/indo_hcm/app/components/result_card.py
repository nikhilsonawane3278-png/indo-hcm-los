"""Compact Chapter 6 result card. Values are rounded for display only (stored unrounded)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from indo_hcm.app.components import theme


def _r(x, n=1):
    return None if x is None else round(x, n)


def show(summary: dict, analysis_id: int | None, warning_count: int) -> None:
    it = summary["intersection"]
    theme.section("★", "Result", summary["method"])
    theme.los_banner(it["los"], "Intersection Level of Service (Table 6.7)",
                     f"Average control delay {it['delay']:.1f} s/PCU")
    c = st.columns(4)
    c[0].metric("Intersection LOS (Table 6.7)", it["los"])
    c[1].metric("Intersection delay dI (s/PCU)", f"{it['delay']:.1f}")
    c[2].metric("Critical v/c XI (Eq. 6.8)", "-" if it["critical_vc"] is None else f"{it['critical_vc']:.3f}")
    c[3].metric("Lost time L (s)", "-" if it["lost_time"] is None else f"{it['lost_time']:g}")
    st.caption(f"L method: {it['lost_time_method']}. " + (it["critical_vc_note"] or ""))
    st.markdown("#### Movement groups")
    groups = pd.DataFrame([{
        "Approach": g["approach_id"], "Group": g["group_id"], "Movements": "".join(g["movements"]),
        "v (PCU/h)": _r(g["v"]), "w (m)": g["w"], "USF0": _r(g["usf0"]), "fbb": _r(g["fbb"], 3),
        "fbr": _r(g["fbr"], 3), "fis": _r(g["fis"], 3), "SF (PCU/h)": _r(g["sf"], 0), "g (s)": g["g"],
        "c (PCU/h)": _r(g["capacity"], 0), "X": _r(g["x"], 3), "d (s/PCU)": _r(g["delay"]),
        "LOS": g["los_delay"]} for g in summary["groups"]])
    st.dataframe(theme.style_los_column(groups), hide_index=True, width="stretch")
    st.markdown("#### Approaches (Eq. 6.15)")
    approaches = pd.DataFrame([{"Approach": a["approach_id"], "Volume (PCU/h)": _r(a["volume"]),
                                "Delay (s/PCU)": _r(a["delay"]), "LOS": a["los"]} for a in summary["approaches"]])
    st.dataframe(theme.style_los_column(approaches), hide_index=True, width="stretch")
    if summary["settings_used"]:
        st.caption("Settings used: " + "; ".join(f"{k} {v}" for k, v in summary["settings_used"].items()))
    if summary["interpretations"]:
        with st.expander("Interpretations disclosed"):
            for k, v in summary["interpretations"].items():
                st.write(f"**{k}**: {v}")
    if summary["errata_cited"]:
        st.caption("Manual errata cited: " + ", ".join(summary["errata_cited"]))
    if warning_count:
        st.caption(f"{warning_count} warning(s) apply to this result.")
    if analysis_id is not None:
        st.success(f"Saved as analysis #{analysis_id}. The trace and charts below are read back from the database.",
                   icon="💾")
    else:
        st.caption("Not saved: the trace and charts below are the records the save would have written.")
    st.caption(f"{summary['method']} · reference data {summary['refdata_version']}")
