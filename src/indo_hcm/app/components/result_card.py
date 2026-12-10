"""Compact Chapter 6 result card. Values are rounded for display only (stored unrounded).
The full step-by-step trace and charts are Step F."""

from __future__ import annotations

import streamlit as st


def _r(x, n=1):
    return None if x is None else round(x, n)


def show(summary: dict, analysis_id: int | None, issues) -> None:
    it = summary["intersection"]
    st.subheader("Result")
    c = st.columns(4)
    c[0].metric("Intersection LOS (Table 6.7)", it["los"])
    c[1].metric("Intersection delay dI (s/PCU)", f"{it['delay']:.1f}")
    c[2].metric("Critical v/c XI (Eq. 6.8)", "-" if it["critical_vc"] is None else f"{it['critical_vc']:.3f}")
    c[3].metric("Lost time L (s)", "-" if it["lost_time"] is None else f"{it['lost_time']:g}")
    st.caption(f"L method: {it['lost_time_method']}. " + (it["critical_vc_note"] or ""))
    st.markdown("**Movement groups**")
    st.dataframe([{
        "Approach": g["approach_id"], "Group": g["group_id"], "Movements": "".join(g["movements"]),
        "v (PCU/h)": _r(g["v"]), "w (m)": g["w"], "USF0": _r(g["usf0"]), "fbb": _r(g["fbb"], 3),
        "fbr": _r(g["fbr"], 3), "fis": _r(g["fis"], 3), "SF (PCU/h)": _r(g["sf"], 0), "g (s)": g["g"],
        "c (PCU/h)": _r(g["capacity"], 0), "X": _r(g["x"], 3), "d (s/PCU)": _r(g["delay"]),
        "LOS": g["los_delay"]} for g in summary["groups"]], hide_index=True)
    st.markdown("**Approaches (Eq. 6.15)**")
    st.dataframe([{"Approach": a["approach_id"], "Volume (PCU/h)": _r(a["volume"]), "Delay (s/PCU)": _r(a["delay"]),
                   "LOS": a["los"]} for a in summary["approaches"]], hide_index=True)
    if summary["settings_used"]:
        st.caption("Settings used: " + "; ".join(f"{k} {v}" for k, v in summary["settings_used"].items()))
    if summary["interpretations"]:
        with st.expander("Interpretations disclosed"):
            for k, v in summary["interpretations"].items():
                st.write(f"**{k}**: {v}")
    if summary["errata_cited"]:
        st.caption("Manual errata cited: " + ", ".join(summary["errata_cited"]))
    warns = [i for i in issues if i.severity == "W"]
    if warns:
        st.caption(f"{len(warns)} warning(s) apply to this result (listed with the inputs above).")
    st.info(f"{summary['step_count']} calculation steps are recorded with equation, inputs, source page and "
            "settings. The expandable step-by-step view and charts come in Step F.", icon="ℹ️")
    if analysis_id is not None:
        st.success(f"Saved as analysis #{analysis_id}.", icon="💾")
    st.caption(f"{summary['method']} · reference data {summary['refdata_version']}")
