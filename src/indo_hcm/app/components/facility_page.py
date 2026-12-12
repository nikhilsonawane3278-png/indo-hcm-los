"""Shared Streamlit page for the chapters built after Chapter 8. Renders a chapter's FacilitySpec:
presets, settings, inputs, check, calculate, stored result, trace, charts and reports. Calls services only."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from indo_hcm.app.components import step_view, theme
from indo_hcm.services import facilities as F
from indo_hcm.services import report_generic


def _fmt(x: Any) -> Any:
    if isinstance(x, float):
        return float(format(x, ".6g"))
    return "-" if x is None else x


def render(key: str) -> None:
    sp = F.spec(key)
    ss = st.session_state
    p = f"{key}_"

    def reset(form: dict, policy: dict) -> None:
        ss[p + "form"], ss[p + "policy"] = form, policy
        ss[p + "v"] = ss.get(p + "v", 0) + 1
        for k in ("outcome", "view", "reports"):
            ss.pop(p + k, None)

    if p + "form" not in ss:
        reset(F.blank_form(sp), F.approved_default(sp))

    def load_example(k: str) -> None:
        reset(F.preset_form(sp, k), F.approved_default(sp))
        ss[p + "preset"], ss[p + "opened"] = k, None

    def new_blank() -> None:
        reset(F.blank_form(sp), F.approved_default(sp))
        ss[p + "preset"] = ss[p + "opened"] = None

    def saved_view(rec: dict) -> dict:
        return {"analysis_id": rec["id"], "outputs": rec["outputs"], "steps": rec["steps"]}

    def open_saved(aid: int) -> None:
        rec = F.open_saved(sp, aid)
        if rec is not None:
            reset(rec["form"], rec["policy"])
            ss[p + "preset"], ss[p + "opened"] = None, aid
            ss[p + "view"] = saved_view(rec)

    def prepare_reports(aid: int) -> None:
        try:
            ss[p + "reports"] = {"analysis_id": aid, "files": report_generic.export_both(sp, aid)}
        except Exception as exc:  # shown to the user
            ss[p + "reports"] = {"analysis_id": aid, "error": f"{type(exc).__name__}: {exc}"}

    with st.sidebar:
        st.header("Start from")
        pres = F.presets(sp)
        if pres:
            choice = st.selectbox("Worked example", list(pres), format_func=pres.get, key=p + "preset_choice")
            st.button("Load worked example", on_click=load_example, args=(choice,), key=p + "btn_load",
                      type="primary")
        st.button("New blank analysis", on_click=new_blank, key=p + "btn_blank")
        st.divider()
        st.header("Saved analyses")
        try:
            saved = F.list_saved(sp, limit=20)
        except Exception as exc:  # database unavailable: the form still works
            saved = []
            st.error(f"Database not available: {exc}")
        if saved:
            sel = st.selectbox("Saved analysis", [r["id"] for r in saved], key=p + "saved_choice",
                               format_func=lambda i: next(f"#{r['id']} {r['title']} · LOS {r['los']} · "
                                                          f"{r['created_at'][:16]}" for r in saved if r["id"] == i))
            st.button("Open", on_click=open_saved, args=(sel,), key=p + "btn_open")
        else:
            st.caption("No saved analyses yet.")

    icon = next((c[3] for c in theme.CHAPTERS if c[0] == sp.chapter), "📐")
    theme.hero(f"Indo-HCM 2017 · Chapter {sp.chapter}",
               f"Chapter {sp.chapter} only. Every value used comes from the chapter's reference data with its "
               "source; interpretations are listed in the settings panel.", icon=icon,
               chips=("Live input check", "Step-by-step trace", "PDF & Excel export"))
    st.title(sp.title)
    if ss.get(p + "preset"):
        k = ss[p + "preset"]
        st.info(f"Loaded {pres[k]}. " + sp.preset_notes.get(k, ""), icon="📘")
    elif ss.get(p + "opened"):
        st.info(f"Opened saved analysis #{ss[p + 'opened']}. Calculating again saves a new analysis.", icon="📂")

    V = ss[p + "v"]
    form, policy = dict(ss[p + "form"]), dict(ss[p + "policy"])
    with st.expander("Interpretation settings (defaults loaded)"):
        for s in F.setting_specs(sp):
            opts = list(s["options"])
            cur = policy.get(s["key"], s["default"])
            policy[s["key"]] = st.selectbox(f"{s['setting_id']} {s['key']}", opts,
                                            index=opts.index(cur) if cur in opts else 0,
                                            format_func=lambda o, s=s: s["labels"].get(o, o), help=s["description"],
                                            key=f"{p}set_{s['key']}_{V}", disabled=len(opts) == 1)

    theme.section(1, "Project details", "Name, location and notes are stored with the analysis")
    sec_no = 1
    c = st.columns(3)
    form["name"] = c[0].text_input("Name", form.get("name") or "", key=f"{p}name_{V}")
    form["location"] = c[1].text_input("Location", form.get("location") or "", key=f"{p}loc_{V}")
    form["notes"] = c[2].text_input("Notes", form.get("notes") or "", key=f"{p}notes_{V}")
    section = None
    cols, n = None, 0
    for f in sp.fields:
        if not all(form.get(k) in vals for k, vals in f.show_if.items()):
            continue
        if f.section != section:
            section = f.section
            sec_no += 1
            theme.section(sec_no, section)
            cols, n = st.columns(4), 0
        label = f.label + (f" ({f.unit})" if f.unit and f.kind not in ("classes", "shares") else "")
        wkey = f"{p}f_{f.key}_{V}"
        if f.kind in ("classes", "shares"):
            df = pd.DataFrame({f"{f.label} ({f.unit})": [form.get(f.key, {}).get(k, 0) for k, _ in sp.classes]},
                              index=[lab for _, lab in sp.classes], dtype="float")
            ed = st.data_editor(df, key=wkey, width="stretch")
            form[f.key] = {k: (0 if pd.isna(x) else float(x)) for (k, _), x in zip(sp.classes, ed.iloc[:, 0])}
            cols, n = st.columns(4), 0
            continue
        col = cols[n % 4]
        n += 1
        if f.kind == "select":
            opts = list(f.options)
            cur = form.get(f.key, f.default)
            form[f.key] = col.selectbox(label, opts, index=opts.index(cur) if cur in opts else 0,
                                        format_func=lambda o, f=f: f.labels.get(o, o), key=wkey, help=f.help or None)
        elif f.kind == "bool":
            form[f.key] = col.checkbox(label, bool(form.get(f.key)), key=wkey, help=f.help or None)
        elif f.kind == "text":
            form[f.key] = col.text_input(label, form.get(f.key) or "", key=wkey, help=f.help or None)
        else:
            cur = form.get(f.key)
            val = col.number_input(label, value=None if cur is None else float(cur), key=wkey,
                                   help=(f.help + " " if f.help else "") + ("Leave blank if not known."
                                                                            if f.optional else ""),
                                   placeholder="not given" if f.optional else None, format="%g")
            form[f.key] = val
    ss[p + "form"], ss[p + "policy"] = form, policy

    theme.section(sec_no + 1, "Check and calculate", "Inputs are checked on every change")
    issues = F.check(sp, form, policy)
    n_err = sum(i.severity == "E" for i in issues)
    (st.error if n_err else st.warning if issues else st.success)(
        f"Input check: {n_err} error(s), {len(issues) - n_err} warning(s).")
    if issues:
        with st.expander("All input messages", expanded=bool(n_err)):
            for i in issues:
                text = f"{i.severity} · **{i.code}**: {i.message}" + (f" ({i.source})" if i.source else "")
                (st.error if i.severity == "E" else st.warning)(text)
    c1, c2 = st.columns([1, 3])
    save = c2.checkbox("Save the analysis to the local database", value=True, key=p + "save")
    if c1.button("Calculate", type="primary", disabled=n_err > 0, key=p + "btn_calc"):
        outcome = F.calculate(sp, form, policy, save=save)
        ss[p + "outcome"] = outcome
        ss.pop(p + "reports", None)
        if outcome.ok and outcome.analysis_id is not None:
            ss[p + "view"] = saved_view(F.open_saved(sp, outcome.analysis_id))
        elif outcome.ok:
            ss[p + "view"] = {"analysis_id": None, "outputs": outcome.summary, "steps": outcome.steps}
        else:
            ss.pop(p + "view", None)
    outcome = ss.get(p + "outcome")
    if outcome is not None and not outcome.ok:
        st.error(f"No result: {outcome.error}")
        for i in outcome.errors:
            st.error(f"**{i.code}**: {i.message}")

    view = ss.get(p + "view")
    if view is None:
        return
    out = view["outputs"]
    theme.section("★", "Result", f"{out['method']}")
    heads = [kv for kv in out["headline"] if not isinstance(kv[1], (dict, list))]
    los = next((v for k, v in heads if k == "LOS"), None)
    if any(k == "LOS" for k, _ in heads):
        theme.los_banner(los, f"Level of Service · Chapter {sp.chapter}",
                         out.get("name") or form.get("name") or "")
    mcols = st.columns(min(4, max(1, len(heads))))
    for i, (k, v) in enumerate(heads):
        mcols[i % len(mcols)].metric(k, "-" if v is None else (format(v, ".4g") if isinstance(v, float) else str(v)))
    st.caption(out.get("los_note", ""))
    for t in out["tables"]:
        st.markdown(f"#### {t['title']}")
        tdf = pd.DataFrame([[_fmt(x) for x in r] for r in t["rows"]], columns=t["columns"]).astype(str)
        st.dataframe(theme.style_los_column(tdf), hide_index=True, width="stretch")
        if t.get("note"):
            st.caption(t["note"])
    st.caption("Settings used: " + "; ".join(f"{k} {v}" for k, v in out["settings_used"].items()))
    if out["errata_cited"]:
        st.caption("Manual errata cited: " + ", ".join(out["errata_cited"]))
    if view["analysis_id"] is not None:
        st.success(f"Saved as analysis #{view['analysis_id']}. The trace, charts and reports below are read back from "
                   "the database.", icon="💾")
    st.caption(f"{out['method']} · reference data {out['refdata_version']}")
    t1, t2, t3 = st.tabs(["Step-by-step calculation", "Charts", "Reports"])
    with t1:
        step_view.show(view["steps"], key=p + "trace", service=F.Presenter(sp), id_help=sp.step_help)
    with t2:
        series = F.chart_data(sp, out)
        figs = report_generic.figures(sp, out)
        if not series:
            st.info("No chart for this analysis.")
        for c in series:
            st.plotly_chart(theme.style_fig(figs[c["key"]]), key=f"{p}chart_{c['key']}", width="stretch")
            st.caption(c["caption"])
    with t3:
        aid = view["analysis_id"]
        if aid is None:
            st.caption("Reports are generated from the saved analysis only. Tick 'Save the analysis' and calculate "
                       "again to produce them.")
            return
        st.caption(f"Both reports are built from analysis #{aid} as stored in the database. Each export is logged.")
        st.button("Prepare PDF and Excel reports", key=p + "btn_reports", on_click=prepare_reports, args=(aid,),
                  type="primary")
        rep = ss.get(p + "reports")
        if rep and rep["analysis_id"] == aid:
            if "error" in rep:
                st.error(f"Report generation failed: {rep['error']}")
            else:
                pdf, xlsx = rep["files"]["pdf"], rep["files"]["xlsx"]
                d1, d2 = st.columns(2)
                d1.download_button("Download PDF report", pdf["data"], file_name=pdf["file_name"], mime=pdf["mime"],
                                   key=p + "dl_pdf", on_click="ignore")
                d2.download_button("Download Excel report", xlsx["data"], file_name=xlsx["file_name"],
                                   mime=xlsx["mime"], key=p + "dl_xlsx", on_click="ignore")
                st.caption(f"Saved copies: {pdf['path']} and {xlsx['path']}.")
