"""Step F: expandable step-by-step calculation view. Shows the stored trace only; computes nothing."""

from __future__ import annotations

from typing import Any

import streamlit as st

from indo_hcm.services import trace_service


def fmt(value: Any) -> str:
    """Display formatting only (the stored value is unrounded)."""
    if isinstance(value, bool) or value is None:
        return "-" if value is None else str(value)
    if isinstance(value, float):
        return format(value, ".6g")
    if isinstance(value, list):
        return "(" + ", ".join(fmt(v) for v in value) + ")"
    return str(value)


def _unit(u: str) -> str:
    return "" if u in ("", "-") else f" {u}"


def step_title(s: dict[str, Any]) -> str:
    star = " · final output" if s["is_final"] else ""
    return f"{s['step_id']} · {s['title']} ({s['equation_id']}) = {fmt(s['result'])}{_unit(s['result_unit'])}{star}"


def source_line(src: dict[str, str]) -> str:
    parts = [src["document"], f"Chapter {src['chapter']}"]
    if src["section"]:
        parts.append(f"Section {src['section']}")
    parts += [src["item"], f"page {src['page']}"]
    return " · ".join(parts)


def render_step(s: dict[str, Any]) -> None:
    st.markdown("**Equation**")
    if s["formula_kind"] == "latex":
        st.latex(s["equation_latex"])
    else:
        st.code(s["equation_latex"], language=None, wrap_lines=True)
    if s["inputs"]:
        rows = ["| Input | Value | Unit | Origin |", "|---|---|---|---|"]
        rows += [f"| {i['name']} | {fmt(i['value'])} | {i['unit'] or '-'} | {i['origin'] or '-'} |" for i in s["inputs"]]
        st.markdown("**Inputs**\n\n" + "\n".join(rows))
    st.markdown("**Substituted values**")
    st.code(s["substituted"] or "-", language=None, wrap_lines=True)
    st.markdown(f"**Result:** {fmt(s['result'])}{_unit(s['result_unit'])}"
                + ("  (final output)" if s["is_final"] else "  (intermediate)"))
    st.markdown(f"**Source:** {source_line(s['source'])}"
                + (f"  \nReference data: {', '.join(s['refdata_ids'])}" if s["refdata_ids"] else ""))
    for t in s["settings_text"]:
        st.info(f"**{t['id']} {t['key']} = {t['value']}**: {t['description']}", icon="⚙️")
    for e in s["errata_text"]:
        st.warning(f"**{e['id']}: {e['title']}** ({e['classification']}; {e['where']}). {e['description']}  \n"
                   f"*Software handling:* {e['handling']}", icon="📕")
    for n in s["notes"]:
        st.caption(n)


def show(steps: list[dict[str, Any]], key: str = "trace", service: Any = trace_service,
         id_help: str = "Checklist steps B1-B23 executed for this analysis.") -> None:
    st.markdown("#### Step-by-step calculation")
    if not steps:
        st.caption("No steps stored for this analysis.")
        return
    ids = service.step_ids(steps)
    c1, c2 = st.columns([3, 1])
    chosen = c1.multiselect("Show steps", ids, default=ids, key=f"{key}_ids",
                            help=id_help)
    final_only = c2.toggle("Final outputs only", key=f"{key}_final")
    picked = [s for s in steps if s["step_id"] in chosen and (s["is_final"] or not final_only)]
    st.caption(f"{len(steps)} steps recorded ({', '.join(ids)}); showing {len(picked)}. Every value is the stored, "
               "unrounded result, shown to 6 significant figures.")
    cats = [c for c in service.present(picked) if c["step_count"]]
    if not cats:
        st.caption("No steps match the filter.")
        return
    tabs = st.tabs([f"{c['label']} ({c['step_count']})" for c in cats])
    for tab, cat in zip(tabs, cats):
        with tab:
            for unit in cat["units"]:
                st.markdown(f"#### {unit['label']}")
                for s in unit["steps"]:
                    with st.expander(step_title(s), key=f"{key}_step_{s['seq']}"):
                        render_step(s)
