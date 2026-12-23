"""Chapter 6: Signalized Intersections - input page (Step E). Calls indo_hcm.services only."""

import sys
from pathlib import Path

_SRC = Path(__file__).resolve().parents[3]
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

import streamlit as st  # noqa: E402

from indo_hcm.app.components import charts, result_card, step_view, theme  # noqa: E402
from indo_hcm.app.components.auth import require_login  # noqa: E402
from indo_hcm.app.components import signalized_form as ui  # noqa: E402
from indo_hcm.services import analysis_service, examples, history_service, report_service  # noqa: E402

theme.setup("Ch 6 Signalized Intersections", "🚦")
require_login()
ss = st.session_state
ui.ensure_state()


def load_example(key: str) -> None:
    preset = examples.preset_form(key)
    ui.load_into_state(preset["form"], preset["policy"])
    ss["preset"] = key
    ss.pop("outcome", None)
    ss.pop("view", None)


def open_saved(analysis_id: int) -> None:
    rec = history_service.open_saved(analysis_id)
    if rec is not None:
        ui.load_into_state(rec["form"], rec["policy"])
        ss["preset"] = None
        ss["opened"] = analysis_id
        ss.pop("outcome", None)
        ss["view"] = saved_view(rec)


def new_blank() -> None:
    from indo_hcm.services.settings_service import approved_default
    from indo_hcm.services.signalized_form import blank_form
    ui.load_into_state(blank_form(), approved_default())
    for k in ("preset", "opened", "outcome", "view"):
        ss.pop(k, None)


def saved_view(rec: dict) -> dict:
    return {"analysis_id": rec["id"], "outputs": rec["outputs"], "steps": rec["steps"],
            "warnings": sum(w["level"] == "warning" for w in rec["warnings"])}


def prepare_reports(analysis_id: int) -> None:
    try:
        ss["reports"] = {"analysis_id": analysis_id, "files": report_service.export_both(analysis_id)}
    except Exception as exc:  # shown to the user; nothing is half-logged because export_both logs per file
        ss["reports"] = {"analysis_id": analysis_id, "error": f"{type(exc).__name__}: {exc}"}


def reports_panel(analysis_id) -> None:
    st.markdown("#### PDF and Excel reports")
    if analysis_id is None:
        st.caption("Reports are generated from the saved analysis only. Tick 'Save the analysis' and calculate "
                   "again to produce them.")
        return
    st.caption(f"Both reports are built from analysis #{analysis_id} as stored in the database (inputs, settings, "
               "full step trace, warnings, errata and references), not from the form on screen. Each export is "
               "logged.")
    st.button("Prepare PDF and Excel reports", key="btn_reports", on_click=prepare_reports, args=(analysis_id,),
              type="primary")
    rep = ss.get("reports")
    if not rep or rep["analysis_id"] != analysis_id:
        return
    if "error" in rep:
        st.error(f"Report generation failed: {rep['error']}")
        return
    c1, c2 = st.columns(2)
    pdf, xlsx = rep["files"]["pdf"], rep["files"]["xlsx"]
    c1.download_button("Download PDF report", pdf["data"], file_name=pdf["file_name"], mime=pdf["mime"],
                       key="dl_pdf", on_click="ignore")
    c2.download_button("Download Excel report", xlsx["data"], file_name=xlsx["file_name"], mime=xlsx["mime"],
                       key="dl_xlsx", on_click="ignore")
    st.caption(f"Saved copies: {pdf['path']} and {xlsx['path']} (export log ids {pdf['export_id']}, "
               f"{xlsx['export_id']}).")


theme.hero("Indo-HCM 2017 · Chapter 6", "Chapter 6 only. Every value used comes from the manual's reference data "
           "with its source; interpretations are listed in the settings panel.", icon="🚦",
           chips=("Delay-based LOS (Table 6.7)", "Movement groups (Table 6.4)", "Settings S1-S12"))
st.title("Chapter 6: Signalized Intersections")

with st.sidebar:
    st.header("Start from")
    choice = st.selectbox("Worked example", list(examples.PRESETS), key="preset_choice",
                          format_func=lambda k: examples.PRESETS[k]["label"])
    st.button("Load worked example", on_click=load_example, args=(choice,), key="btn_load_example",
              type="primary")
    st.button("New blank intersection", on_click=new_blank, key="btn_blank")
    st.divider()
    st.header("Saved analyses")
    try:
        saved = history_service.list_saved(limit=20)
    except Exception as exc:  # database unavailable: the form still works
        saved = []
        st.error(f"Database not available: {exc}")
    if saved:
        sel = st.selectbox("Saved analysis", [r["id"] for r in saved], key="saved_choice",
                           format_func=lambda i: next(f"#{r['id']} {r['title']} · LOS {r['los']} · "
                                                      f"{r['created_at'][:16]}" for r in saved if r["id"] == i))
        st.button("Open", on_click=open_saved, args=(sel,), key="btn_open_saved")
    else:
        st.caption("No saved analyses yet.")

if ss.get("preset"):
    p = examples.preset_form(ss["preset"])
    with st.container(border=True):
        st.markdown(f"**Loaded: {p['label']}** ({p['pages']}). Printed result: {p['printed_result']}.")
        st.warning("S1 is set to the example's volume convention (V x PHF) so the printed values can be "
                   "reproduced. This is for validation only: switch S1 back to Eq. 6.1 for real analyses.",
                   icon="⚠️")
        with st.expander("Inputs that differ from the example's statement (errata)"):
            st.dataframe([{"Input": k, "Value used": str(v["value"]), "Why": v["note"]}
                          for k, v in p["notes"].items()], hide_index=True)
elif ss.get("opened"):
    st.info(f"Opened saved analysis #{ss['opened']}. Calculating again saves a new analysis.", icon="📂")

ui.settings_panel()

form = ui.form_from_state()
policy = ui.policy_from_state()
issues = analysis_service.check(form, policy)
n_err = sum(i.severity == "E" for i in issues)
n_warn = len(issues) - n_err

ui.general_section(issues)
ui.phases_section(issues)
ui.approaches_section(issues)

theme.section(4, "Check and calculate", "Inputs are checked on every change")
form = ui.form_from_state()
checked = analysis_service.check(form, policy)
if checked != issues and not ss.get("_recheck"):
    # Rows added during this run (new phases, approaches or groups) change the messages: show them inline.
    ss["_recheck"] = True
    st.rerun()
ss["_recheck"] = False
issues = checked
n_err = sum(i.severity == "E" for i in issues)
n_warn = len(issues) - n_err
summary_line = f"Input check: {n_err} error(s), {n_warn} warning(s)."
(st.error if n_err else st.warning if n_warn else st.success)(summary_line)
if issues:
    with st.expander("All input messages", expanded=bool(n_err)):
        for i in issues:
            text = f"{i.severity} · {i.scope} · **{i.code}**: {i.message}" + (f" ({i.source})" if i.source else "")
            (st.error if i.severity == "E" else st.warning)(text)
c1, c2 = st.columns([1, 3])
save = c2.checkbox("Save the analysis to the local database", value=True, key="save_flag")
if c1.button("Calculate", type="primary", disabled=n_err > 0, key="btn_calculate"):
    outcome = analysis_service.calculate(form, policy, save=save)
    ss["outcome"] = outcome
    if outcome.ok and outcome.analysis_id is not None:
        ss["view"] = saved_view(history_service.open_saved(outcome.analysis_id))  # read back from SQLite
    elif outcome.ok:
        ss["view"] = {"analysis_id": None, "outputs": outcome.summary, "steps": outcome.steps,
                      "warnings": len(outcome.warnings)}
    else:
        ss.pop("view", None)

outcome = ss.get("outcome")
if outcome is not None and not outcome.ok:
    st.error(f"No result: {outcome.error}")
    for i in outcome.errors:
        st.error(f"{i.scope} · **{i.code}**: {i.message}")

view = ss.get("view")
if view is not None:
    if ss.get("opened") == view["analysis_id"] and outcome is None:
        st.info(f"Showing the stored result of analysis #{view['analysis_id']}.", icon="📂")
    result_card.show(view["outputs"], view["analysis_id"], view["warnings"])
    tab_trace, tab_charts, tab_reports = st.tabs(["Step-by-step calculation", "Charts", "Reports"])
    with tab_trace:
        step_view.show(view["steps"])
    with tab_charts:
        charts.show(view["outputs"])
    with tab_reports:
        reports_panel(view["analysis_id"])
