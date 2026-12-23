"""Chapter 8: Unsignalized Intersections - input, results, trace, charts and reports.
Calls indo_hcm.services only (services.unsignalized and services.report_ch08)."""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[3]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from indo_hcm.app.components import step_view, theme  # noqa: E402
from indo_hcm.app.components.auth import require_login  # noqa: E402
from indo_hcm.services import report_ch08  # noqa: E402
from indo_hcm.services import unsignalized as svc  # noqa: E402

theme.setup("Ch 8 Unsignalized Intersections", "🛑")
require_login()
ss = st.session_state
TRI = {"not stated": None, "yes": True, "no": False}
TRI_BACK = {v: k for k, v in TRI.items()}
CLASSES = svc.vehicle_classes()


def _reset(form: dict, policy: dict) -> None:
    ss["ch8_form"], ss["ch8_policy"] = form, policy
    ss["ch8_v"] = ss.get("ch8_v", 0) + 1  # new widget keys, so the widgets show the loaded values
    for k in ("ch8_outcome", "ch8_view", "ch8_reports"):
        ss.pop(k, None)


if "ch8_form" not in ss:
    _reset(svc.blank_form(), svc.approved_default())
V = ss["ch8_v"]


def load_example(key: str) -> None:
    _reset(svc.preset_form(key), svc.approved_default())
    ss["ch8_preset"], ss["ch8_opened"] = key, None


def new_blank() -> None:
    _reset(svc.blank_form(), svc.approved_default())
    ss["ch8_preset"] = ss["ch8_opened"] = None


def saved_view(rec: dict) -> dict:
    return {"analysis_id": rec["id"], "outputs": rec["outputs"], "steps": rec["steps"],
            "warnings": sum(w["level"] == "warning" for w in rec["warnings"])}


def open_saved(analysis_id: int) -> None:
    rec = svc.open_saved(analysis_id)
    if rec is not None:
        _reset(rec["form"], rec["policy"])
        ss["ch8_preset"], ss["ch8_opened"] = None, analysis_id
        ss["ch8_view"] = saved_view(rec)


def prepare_reports(analysis_id: int) -> None:
    try:
        ss["ch8_reports"] = {"analysis_id": analysis_id, "files": report_ch08.export_both(analysis_id)}
    except Exception as exc:  # shown to the user
        ss["ch8_reports"] = {"analysis_id": analysis_id, "error": f"{type(exc).__name__}: {exc}"}


def fmt(x, n=2):
    return "-" if x is None else round(x, n)


# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("Start from")
    presets = svc.presets()
    choice = st.selectbox("Worked example", list(presets), format_func=presets.get, key="ch8_preset_choice")
    st.button("Load worked example", on_click=load_example, args=(choice,), key="ch8_btn_load", type="primary")
    st.button("New blank intersection", on_click=new_blank, key="ch8_btn_blank")
    st.divider()
    st.header("Saved analyses")
    try:
        saved = svc.list_saved(limit=20)
    except Exception as exc:  # database unavailable: the form still works
        saved = []
        st.error(f"Database not available: {exc}")
    if saved:
        sel = st.selectbox("Saved analysis", [r["id"] for r in saved], key="ch8_saved_choice",
                           format_func=lambda i: next(f"#{r['id']} {r['title']} · LOS {r['los']} · "
                                                      f"{r['created_at'][:16]}" for r in saved if r["id"] == i))
        st.button("Open", on_click=open_saved, args=(sel,), key="ch8_btn_open")
    else:
        st.caption("No saved Chapter 8 analyses yet.")

theme.hero("Indo-HCM 2017 · Chapter 8", "Chapter 8 only (two-way stop/uncontrolled, Movements 1-12, Eq. 8.1-8.14, "
           "Tables 8.1-8.9). LOS is given per movement from v/c (Table 8.9); the manual defines no intersection LOS.",
           icon="🛑", chips=("Movement LOS (Table 8.9)", "Gap acceptance", "Settings S8-1 to S8-14"))
st.title("Chapter 8: Unsignalized Intersections")
if ss.get("ch8_preset"):
    st.info(f"Loaded {presets[ss['ch8_preset']]}. 'All heavy vehicles' of the example are entered as 2/3-axle HCV "
            "with the example's PCU 2.34 as a site-specific value (validation only, E8-04).", icon="📘")
elif ss.get("ch8_opened"):
    st.info(f"Opened saved analysis #{ss['ch8_opened']}. Calculating again saves a new analysis.", icon="📂")

form, policy = ss["ch8_form"], dict(ss["ch8_policy"])
help_ = svc.field_help()

# --------------------------------------------------------------------------- settings
with st.expander("Interpretation settings S8-1 to S8-14 (approved defaults loaded)"):
    for spec in svc.setting_specs():
        key = spec["key"]
        if key == "large_vehicle_classes":
            continue
        opts = list(spec["options"])
        cur = policy.get(key, spec["default"])
        policy[key] = st.selectbox(f"{spec['setting_id']} {key}", opts, index=opts.index(cur) if cur in opts else 0,
                                   format_func=lambda o, s=spec: s["labels"].get(o, o), help=spec["description"],
                                   key=f"ch8_set_{key}_{V}", disabled=len(opts) == 1)
    if policy.get("large_vehicle_set") == "user_selected":
        policy["large_vehicle_classes"] = st.multiselect(
            "S8-2 large vehicle classes", [c["key"] for c in CLASSES],
            default=list(policy.get("large_vehicle_classes") or ()), key=f"ch8_lvc_{V}",
            format_func=lambda k: svc.CLASS_LABELS[k])
    changed = svc.changed_from_default(policy)
    st.caption("Changed from the approved defaults: " + (", ".join(f"{k} = {v}" for k, v in changed.items())
                                                         if changed else "none"))

# --------------------------------------------------------------------------- 1. intersection
theme.section(1, "Intersection", "Legs, major road configuration and channelisation")
c = st.columns(3)
form["name"] = c[0].text_input("Name", form["name"], key=f"ch8_name_{V}")
form["location"] = c[1].text_input("Location", form["location"], key=f"ch8_loc_{V}")
form["notes"] = c[2].text_input("Notes", form["notes"], key=f"ch8_notes_{V}")
c = st.columns(4)
form["legs"] = c[0].radio("Number of legs", [3, 4], index=[3, 4].index(form["legs"]) if form["legs"] in (3, 4)
                          else 1, horizontal=True, key=f"ch8_legs_{V}", help=help_.get("legs"))
cfgs = list(svc.CONFIG_LABELS)
form["major_configuration"] = c[1].selectbox(
    "Major road", cfgs, index=cfgs.index(form["major_configuration"]) if form["major_configuration"] in cfgs else 0,
    format_func=svc.CONFIG_LABELS.get, key=f"ch8_cfg_{V}", help=help_.get("major_configuration"))
for col, fld, label in ((c[2], "lt3_channelized", "Movement 3 left turn channelised"),
                        (c[3], "lt6_channelized", "Movement 6 left turn channelised")):
    form[fld] = TRI[col.selectbox(label, list(TRI), index=list(TRI).index(TRI_BACK[form.get(fld)]),
                                  key=f"ch8_{fld}_{V}", help=help_.get(fld))]

# --------------------------------------------------------------------------- 2. base conditions
theme.section(2, "Base conditions", "Sec. 8.3")
bc_cols = st.columns(4)
for n, b in enumerate(svc.base_conditions()):
    cur = TRI_BACK[form["base_conditions"].get(b["id"])]
    form["base_conditions"][b["id"]] = TRI[bc_cols[n % 4].selectbox(
        f"{b['id']}: {b['text']}", list(TRI), index=list(TRI).index(cur), key=f"ch8_bc_{b['id']}_{V}")]

# --------------------------------------------------------------------------- 3. volumes
theme.section(3, "Classified turning volumes", "Vehicles per hour by class and movement")
moves = svc.movement_list(form["legs"])
rows = {m["label"]: {cl["key"]: form["volumes"].get(str(m["number"]), {}).get(cl["key"], 0) for cl in CLASSES}
        for m in moves}
df = pd.DataFrame.from_dict(rows, orient="index")
edited = st.data_editor(
    df, key=f"ch8_vol_{V}_{form['legs']}", width="stretch",
    column_config={cl["key"]: st.column_config.NumberColumn(cl["label"], min_value=0, step=1, format="%d")
                   for cl in CLASSES})
form["volumes"] = {str(m["number"]): {cl: (0 if pd.isna(x) else x) for cl, x in edited.loc[m["label"]].items()}
                   for m in moves}
st.caption("Vehicles per hour by class, as counted. PCU factors come from Table 8.3 (two-wheelers 0.48 on the major "
           "through movement, 0.34 elsewhere). Movements 2 and 5 (rank 1) are counted for conflicting flows only.")

with st.expander("Site-specific values (Annexure 8A critical gap, Annexure 8B PCU): optional overrides"):
    st.caption("Leave blank to use the chapter tables. Any value entered is used in place of the table and flagged "
               "as site-specific in the trace and report.")
    analysed = [m for m in moves if m["analysed"]]
    gap_df = pd.DataFrame({"Critical gap tc (s)": [form["site_critical_gap"].get(str(m["number"]))
                                                    for m in analysed]},
                          index=[m["label"] for m in analysed], dtype="float")
    gap_ed = st.data_editor(gap_df, key=f"ch8_gap_{V}_{form['legs']}", width="stretch")
    form["site_critical_gap"] = {str(m["number"]): float(v) for m, v in
                                 zip(analysed, gap_ed["Critical gap tc (s)"]) if not pd.isna(v)}
    pcu_df = pd.DataFrame({"PCU": [form["site_pcu"].get(cl["key"]) for cl in CLASSES]},
                          index=[cl["label"] for cl in CLASSES], dtype="float")
    pcu_ed = st.data_editor(pcu_df, key=f"ch8_pcu_{V}", width="stretch")
    form["site_pcu"] = {cl["key"]: float(v) for cl, v in zip(CLASSES, pcu_ed["PCU"]) if not pd.isna(v)}

ss["ch8_form"], ss["ch8_policy"] = form, policy

# --------------------------------------------------------------------------- 4. check and calculate

theme.section(4, "Check and calculate", "Inputs are checked on every change")
issues = svc.check(form, policy)
n_err = sum(i.severity == "E" for i in issues)
n_warn = len(issues) - n_err
(st.error if n_err else st.warning if n_warn else st.success)(
    f"Input check: {n_err} error(s), {n_warn} warning(s).")
if issues:
    with st.expander("All input messages", expanded=bool(n_err)):
        for i in issues:
            text = f"{i.severity} · {i.scope} · **{i.code}**: {i.message}" + (f" ({i.source})" if i.source else "")
            (st.error if i.severity == "E" else st.warning)(text)
c1, c2 = st.columns([1, 3])
save = c2.checkbox("Save the analysis to the local database", value=True, key="ch8_save")
if c1.button("Calculate", type="primary", disabled=n_err > 0, key="ch8_btn_calc"):
    outcome = svc.calculate(form, policy, save=save)
    ss["ch8_outcome"] = outcome
    ss.pop("ch8_reports", None)
    if outcome.ok and outcome.analysis_id is not None:
        ss["ch8_view"] = saved_view(svc.open_saved(outcome.analysis_id))  # read back from SQLite
    elif outcome.ok:
        ss["ch8_view"] = {"analysis_id": None, "outputs": outcome.summary, "steps": outcome.steps,
                          "warnings": len(outcome.warnings)}
    else:
        ss.pop("ch8_view", None)

outcome = ss.get("ch8_outcome")
if outcome is not None and not outcome.ok:
    st.error(f"No result: {outcome.error}")
    for i in outcome.errors:
        st.error(f"{i.scope} · **{i.code}**: {i.message}")

view = ss.get("ch8_view")
if view is not None:
    out = view["outputs"]
    theme.section("★", "Result", out["method"])
    theme.los_banner(out["critical_los"], "LOS of the critical movement (Table 8.9)",
                     f"Movement {out['critical_movement'] or '-'} · highest v/c "
                     + ("-" if out["critical_vc"] is None else f"{out['critical_vc']:.2f}"))
    c = st.columns(3)
    c[0].metric("Critical movement (highest v/c)", out["critical_movement"] or "-")
    c[1].metric("Highest v/c", "-" if out["critical_vc"] is None else f"{out['critical_vc']:.2f}")
    c[2].metric("LOS of that movement (Table 8.9)", out["critical_los"] or "-")
    st.caption(out["intersection_los_note"])
    st.dataframe(theme.style_los_column(pd.DataFrame([{"Movement": m["movement"], "Rank": m["rank"], "Status": m["status"], "v (PCU/h)": fmt(m["v"], 1),
                   "Vc (PCU/h)": fmt(m["vc"], 1), "Vc equation": m["vc_reference"], "PLV": fmt(m["plv"]),
                   "tc (s)": fmt(m["tc"]), "tf (s)": fmt(m["tf"]), "c (PCU/h)": fmt(m["capacity"], 0),
                   "v/c": fmt(m["vc_ratio"], 3), "LOS": m["los"] or "-", "Note": m["note"] or ""}
                  for m in out["movements"]]).astype(str)), hide_index=True, width="stretch")
    st.caption("Settings used: " + "; ".join(f"{k} {v}" for k, v in out["settings_used"].items()))
    if out["interpretations"]:
        with st.expander("Interpretations disclosed"):
            for k, v in out["interpretations"].items():
                st.write(f"**{k}**: {v}")
    if out["errata_cited"]:
        st.caption("Manual errata cited: " + ", ".join(out["errata_cited"]))
    if view["analysis_id"] is not None:
        st.success(f"Saved as analysis #{view['analysis_id']}. The trace, charts and reports below are read back "
                   "from the database.", icon="💾")
    st.caption(f"{out['method']} · reference data {out['refdata_version']}")

    tab_trace, tab_charts, tab_reports = st.tabs(["Step-by-step calculation", "Charts", "Reports"])
    with tab_trace:
        step_view.show(view["steps"], key="ch8_trace", service=svc,
                       id_help="Chapter 8 calculation steps C1-C12 executed for this analysis.")
    with tab_charts:
        data = svc.chart_data(out)
        figs = report_ch08.figures(data)
        if not figs:
            st.info("No movement was computed, so there is nothing to chart.")
        else:
            st.plotly_chart(theme.style_fig(figs["vc"]), key="ch8_chart_vc", width="stretch")
            st.caption(data["vc_caption"])
            st.plotly_chart(theme.style_fig(figs["capacity"]), key="ch8_chart_cap", width="stretch")
            st.caption(data["capacity_caption"])
    with tab_reports:
        st.markdown("#### PDF and Excel reports")
        aid = view["analysis_id"]
        if aid is None:
            st.caption("Reports are generated from the saved analysis only. Tick 'Save the analysis' and calculate "
                       "again to produce them.")
        else:
            st.caption(f"Both reports are built from analysis #{aid} as stored in the database. Each export is "
                       "logged.")
            st.button("Prepare PDF and Excel reports", key="ch8_btn_reports", on_click=prepare_reports, args=(aid,),
                      type="primary")
            rep = ss.get("ch8_reports")
            if rep and rep["analysis_id"] == aid:
                if "error" in rep:
                    st.error(f"Report generation failed: {rep['error']}")
                else:
                    pdf, xlsx = rep["files"]["pdf"], rep["files"]["xlsx"]
                    d1, d2 = st.columns(2)
                    d1.download_button("Download PDF report", pdf["data"], file_name=pdf["file_name"],
                                       mime=pdf["mime"], key="ch8_dl_pdf", on_click="ignore")
                    d2.download_button("Download Excel report", xlsx["data"], file_name=xlsx["file_name"],
                                       mime=xlsx["mime"], key="ch8_dl_xlsx", on_click="ignore")
                    st.caption(f"Saved copies: {pdf['path']} and {xlsx['path']}.")
