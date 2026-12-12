"""Chapter 6 input form. Widgets are keyed in st.session_state; the form dict is rebuilt from them
on every run and handed to the services layer. No calculation happens here."""

from __future__ import annotations

from typing import Any, Callable

import streamlit as st

from indo_hcm.app.components import theme
from indo_hcm.services import settings_service as settings
from indo_hcm.services import signalized_form as sf

MOVEMENT_LABELS = {"L": "Left (L)", "T": "Through (T)", "R": "Right (R)"}
FLAG_LABELS = {
    "exclusive_left_lane": "Exclusive left-turn lane",
    "exclusive_right_lane": "Exclusive right-turn lane",
    "exclusive_right_phase": "Exclusive right-turn phase",
    "bus_stop_within_75m": "Bus stop within 75 m of the stop line",
    "bus_bay": "Bus bay provided",
    "buses_hinder_discharge": "Stopped buses hinder discharge",
    "anticipation_effect": "Anticipation effect (initial surge)",
    "flare_effect": "Flare effect (initial surge)",
}
TRI = {None: "Not stated", True: "Yes", False: "No"}
MAX_PHASES, MAX_APPROACHES, MAX_GROUPS = 8, 6, 3

ss = st.session_state


# --- state <-> form -------------------------------------------------------------------------

def _put(key: str, value: Any) -> None:
    ss[key] = value


def load_into_state(form: dict[str, Any], policy: dict[str, str]) -> None:
    """Write a whole form and its settings into the widget state (used by presets, Open and Reset)."""
    for k in [k for k in ss.keys() if isinstance(k, str) and k.startswith(("f_", "ph", "ap", "pol_"))]:
        del ss[k]
    _put("f_name", form.get("name", ""))
    _put("f_location", form.get("location", ""))
    _put("f_notes", form.get("notes", ""))
    _put("f_cycle", form.get("cycle_length"))
    _put("f_T", form.get("analysis_period"))
    _put("f_L", form.get("lost_time"))
    _put("f_nphases", len(form["phases"]))
    for i, p in enumerate(form["phases"]):
        _put(f"ph{i}_id", p["id"])
        _put(f"ph{i}_green", p["green"])
        _put(f"ph{i}_amber", p["amber"])
        _put(f"ph{i}_allred", p.get("all_red", 0.0))
    _put("f_napproaches", len(form["approaches"]))
    for j, a in enumerate(form["approaches"]):
        _load_approach(j, a)
    for key, value in settings.make_policy(policy).as_dict().items():
        _put(f"pol_{key}", value)


def _load_approach(j: int, a: dict[str, Any]) -> None:
    p = f"ap{j}_"
    for k in ("id", "width", "phf", "lanes", "volume_mode", "buses_per_hour", "land_use", "bus_blockage_time",
              "surge_level", "surge_ratio"):
        _put(p + k, a.get(k))
    for f in sf.APPROACH_FLAGS:
        _put(p + f, bool(a.get(f)))
    for m in sf.MOVEMENTS:
        _put(f"{p}vol_{m}", float((a.get("volumes_pcu") or {}).get(m, 0.0)))
        for c in sf.vehicle_classes():
            _put(f"{p}cls_{m}_{c['key']}", float(((a.get("volumes_classified") or {}).get(m) or {}).get(c["key"], 0.0)))
    _put(p + "ngroups", len(a["groups"]))
    for k, g in enumerate(a["groups"]):
        _load_group(j, k, g)


def _load_group(j: int, k: int, g: dict[str, Any]) -> None:
    p = f"ap{j}_g{k}_"
    for key in ("id", "width", "effective_green", "initial_queue", "wr", "bus_blockage_applies", "surge_duration"):
        _put(p + key, g.get(key))
    _put(p + "movements", list(g.get("movements") or []))
    _put(p + "phases", list(g.get("phases") or []))


def ensure_state() -> None:
    """First run: the blank form with the approved settings. Later runs: keep the values of widgets
    that are currently hidden (Streamlit would otherwise drop them)."""
    if "f_nphases" not in ss:
        load_into_state(sf.blank_form(), settings.approved_default())
    for k in [k for k in ss.keys() if isinstance(k, str) and k.startswith(("f_", "ph", "ap", "pol_"))]:
        ss[k] = ss[k]


def policy_from_state() -> dict[str, str]:
    return {s.key: ss.get(f"pol_{s.key}", s.default) for s in settings.setting_specs()}


def form_from_state() -> dict[str, Any]:
    phases = [{"id": ss[f"ph{i}_id"], "green": ss[f"ph{i}_green"], "amber": ss[f"ph{i}_amber"],
               "all_red": ss[f"ph{i}_allred"]} for i in range(ss["f_nphases"]) if f"ph{i}_id" in ss]
    approaches = []
    for j in range(ss["f_napproaches"]):
        p = f"ap{j}_"
        if p + "id" not in ss:
            continue
        blank = sf.new_approach(ss[p + "id"])
        a = {k: ss.get(p + k, blank[k]) for k in ("id", "width", "phf", "lanes", "volume_mode", "buses_per_hour",
                                                  "land_use", "bus_blockage_time", "surge_level", "surge_ratio")}
        a.update({f: bool(ss.get(p + f, blank[f])) for f in sf.APPROACH_FLAGS})
        a["volumes_pcu"] = {m: ss.get(f"{p}vol_{m}", 0.0) for m in sf.MOVEMENTS}
        a["volumes_classified"] = {m: {c["key"]: ss.get(f"{p}cls_{m}_{c['key']}", 0.0)
                                       for c in sf.vehicle_classes()} for m in sf.MOVEMENTS}
        a["groups"] = []
        for k in range(ss.get(p + "ngroups", 0)):
            g = f"{p}g{k}_"
            if g + "id" not in ss:
                continue
            gblank = sf.new_group(ss[g + "id"])
            a["groups"].append({key: ss.get(g + key, gblank[key]) for key in (
                "id", "movements", "width", "phases", "effective_green", "initial_queue", "wr",
                "bus_blockage_applies", "surge_duration")})
        approaches.append(a)
    return {"name": ss.get("f_name", ""), "location": ss.get("f_location", ""), "notes": ss.get("f_notes", ""),
            "cycle_length": ss.get("f_cycle"), "analysis_period": ss.get("f_T"), "lost_time": ss.get("f_L"),
            "phases": phases, "approaches": approaches}


# --- callbacks ------------------------------------------------------------------------------

def prefill_all_g() -> None:
    """S3: set every group's g to G - amber of its phase (groups with several phases are left as they are)."""
    form = form_from_state()
    for j, a in enumerate(form["approaches"]):
        for k, g in enumerate(a["groups"]):
            value = sf.prefill_g(form, g)
            if value is not None:
                ss[f"ap{j}_g{k}_effective_green"] = value


def apply_suggested_groups(j: int) -> None:
    form = form_from_state()
    a = form["approaches"][j]
    groups = sf.suggest_groups(a)
    if not groups:
        return
    phase = (a["groups"][0]["phases"] if a["groups"] else [form["phases"][0]["id"]]) if form["phases"] else []
    new = []
    for n, moves in enumerate(groups):
        gid = a["id"] if n == 0 else f"{a['id']}-{''.join(moves)}"
        width = a["width"] if len(groups) == 1 else None
        g = sf.new_group(gid, moves, width, phase)
        g["effective_green"] = sf.prefill_g(form, g)
        new.append(g)
    for k in range(MAX_GROUPS):
        for key in [x for x in ss.keys() if isinstance(x, str) and x.startswith(f"ap{j}_g{k}_")]:
            del ss[key]
    ss[f"ap{j}_ngroups"] = len(new)
    for k, g in enumerate(new):
        _load_group(j, k, g)


# --- widgets --------------------------------------------------------------------------------

def _default(key: str, value: Any) -> None:
    if key not in ss:
        ss[key] = value


def _label(spec_key: str) -> str:
    spec = sf.FIELD_SPECS[spec_key]
    return spec["label"] + (f" ({spec['unit']})" if spec["unit"] else "")


def number(key: str, spec_key: str, default: Any = 0.0, *, min_value=None, step=None, fmt=None,
           placeholder=None, disabled=False, container=st, label=None) -> Any:
    _default(key, default)
    return container.number_input(label or _label(spec_key), key=key, min_value=min_value, step=step,
                                  format=fmt, placeholder=placeholder, disabled=disabled,
                                  help=sf.FIELD_SPECS[spec_key]["help"] or None)


def issues_here(issues, scope: str, show: Callable | None = None) -> None:
    for i in issues:
        if i.scope == scope:
            text = f"**{i.code}**: {i.message}" + (f" ({i.source})" if i.source else "") \
                   + (f" [errata {', '.join(i.errata)}]" if i.errata else "")
            (st.error if i.severity == "E" else st.warning)(text, icon="⛔" if i.severity == "E" else "⚠️")


# --- sections -------------------------------------------------------------------------------

def settings_panel() -> None:
    policy = policy_from_state()
    changed = settings.changed_from_default(policy)
    title = "Interpretation settings S1-S12" + (f" ({len(changed)} changed from approved defaults)" if changed
                                                  else " (approved defaults)")
    with st.expander(title, expanded=bool(changed)):
        st.caption("Each option is a reading of the Indo-HCM 2017 manual itself. The approved default is "
                   "pre-selected and marked. The option used is printed on every result step it affects.")
        for spec in settings.setting_specs():
            key = f"pol_{spec.key}"
            _default(key, spec.default)
            st.selectbox(
                f"{spec.setting_id} · {spec.key}", spec.options, key=key,
                format_func=lambda o, s=spec: s.labels[o] + ("  (approved default)" if o == s.default else ""),
                help=spec.description, disabled=len(spec.options) == 1)
        st.button("Reset all settings to the approved defaults", on_click=_reset_policy, key="btn_reset_policy")
    if changed:
        st.warning("Settings differ from the approved defaults: "
                   + "; ".join(f"{k} = {v}" for k, v in changed.items()), icon="⚙️")


def _reset_policy() -> None:
    for k, v in settings.approved_default().items():
        ss[f"pol_{k}"] = v


def general_section(issues) -> None:
    theme.section(1, "Intersection and analysis period", "Cycle length, analysis period T and lost time L")
    hints = sf.manual_hints()
    c1, c2 = st.columns([2, 1])
    _default("f_name", "")
    c1.text_input("Intersection name", key="f_name")
    _default("f_location", "")
    c2.text_input("Location (optional)", key="f_location")
    c1, c2, c3 = st.columns(3)
    number("f_cycle", "cycle_length", 112.0, min_value=0.0, step=1.0, container=c1)
    number("f_T", "analysis_period", None, min_value=0.0, step=0.05, fmt="%.2f", container=c2,
           placeholder=f"blank = {hints['analysis_period']['value']} h (manual)")
    policy = policy_from_state()
    calc_L = policy["lost_time"] == "cycle_minus_effective_greens"
    number("f_L", "lost_time", None, min_value=0.0, step=1.0, container=c3, disabled=calc_L,
           placeholder="calculated (S4)" if calc_L else "blank = XI not computed")
    st.caption("Lost time L: " + ("**calculated** as C minus the sum of effective greens of the critical groups "
                                  "(S4); any value typed above is ignored." if calc_L else
                                  "**user input** (S4). Choose the calculated option in the settings panel to "
                                  "have it computed. The method used is labelled on the result."))
    _default("f_notes", "")
    st.text_area("Notes (optional)", key="f_notes", height=68)
    issues_here(issues, "intersection")


def phases_section(issues) -> None:
    theme.section(2, "Signal phasing and timings", "Green, amber and all-red per phase")
    _default("f_nphases", 4)
    st.number_input("Number of phases", min_value=1, max_value=MAX_PHASES, step=1, key="f_nphases")
    cols = st.columns(4)
    for c, text in zip(cols, ("Phase id", "Green G (s)", "Amber (s)", "All-red (s)")):
        c.markdown(f"**{text}**")
    for i in range(ss["f_nphases"]):
        new = sf.new_phase(i + 1)
        c = st.columns(4)
        _default(f"ph{i}_id", new["id"])
        c[0].text_input("Phase id", key=f"ph{i}_id", label_visibility="collapsed")
        number(f"ph{i}_green", "green", new["green"], min_value=0.0, step=1.0, container=c[1],
               label=f"Green G {i + 1}")
        number(f"ph{i}_amber", "amber", new["amber"], min_value=0.0, step=1.0, container=c[2],
               label=f"Amber {i + 1}")
        number(f"ph{i}_allred", "all_red", new["all_red"], min_value=0.0, step=1.0, container=c[3],
               label=f"All-red {i + 1}")
        issues_here(issues, f"phase {ss[f'ph{i}_id']}")
    total = sum((ss.get(f"ph{i}_green") or 0) + (ss.get(f"ph{i}_amber") or 0) + (ss.get(f"ph{i}_allred") or 0)
                for i in range(ss["f_nphases"]))
    st.caption(f"Sum of phase intervals = {total:g} s; cycle length C = {ss.get('f_cycle')} s. "
               "C is used as entered (S12).")
    st.button("Fill effective green g = G - amber for every group (S3)", on_click=prefill_all_g, key="btn_prefill_g")


def approaches_section(issues) -> None:
    theme.section(3, "Approaches", "Geometry, volumes, buses, initial surge and movement groups")
    _default("f_napproaches", 4)
    st.number_input("Number of approaches", min_value=1, max_value=MAX_APPROACHES, step=1, key="f_napproaches")
    names = []
    for j in range(ss["f_napproaches"]):
        _default(f"ap{j}_id", f"A{j + 1}")
        names.append(ss[f"ap{j}_id"] or f"A{j + 1}")
    tabs = st.tabs(names)
    for j, tab in enumerate(tabs):
        with tab:
            approach_inputs(j, issues)


def approach_inputs(j: int, issues) -> None:
    p = f"ap{j}_"
    blank = sf.new_approach(ss[p + "id"] or f"A{j + 1}", ss.get("ph0_id", "P1"))
    for key, value in blank.items():
        if key not in ("groups", "volumes_pcu", "volumes_classified"):
            _default(p + key, value)
    policy = policy_from_state()
    hints = sf.manual_hints()

    st.markdown("##### Geometry")
    c = st.columns(4)
    c[0].text_input("Approach id", key=p + "id")
    number(p + "width", "width", 7.0, min_value=0.0, step=0.5, container=c[1])
    _default(p + "lanes", None)
    c[2].number_input("Number of lanes (optional)", min_value=1, step=1, key=p + "lanes",
                      help=sf.FIELD_SPECS["lanes"]["help"])
    st.caption(f"Eq. 6.2 was calibrated for widths {hints['width_low']['value']} to {hints['width_high']['value']} m.")
    c = st.columns(3)
    for n, f in enumerate(("exclusive_left_lane", "exclusive_right_lane", "exclusive_right_phase")):
        c[n].checkbox(FLAG_LABELS[f], key=p + f)

    st.markdown("##### Traffic volumes")
    c = st.columns([1, 3])
    number(p + "phf", "phf", 0.9, min_value=0.0, step=0.01, fmt="%.2f", container=c[0])
    c[1].radio("Volume input", sf.VOLUME_MODES, key=p + "volume_mode", horizontal=True,
               format_func=lambda m: {"pcu": "PCU/h directly",
                                      "classified": "Classified counts (veh/h), converted with Table 6.3"}[m])
    if ss[p + "volume_mode"] == "pcu":
        c = st.columns(3)
        for n, m in enumerate(sf.MOVEMENTS):
            _default(f"{p}vol_{m}", 0.0)
            c[n].number_input(f"{MOVEMENT_LABELS[m]} (PCU/h)", min_value=0.0, step=1.0, key=f"{p}vol_{m}")
    else:
        classes = sf.vehicle_classes()
        st.caption("PCU values of Table 6.3 (p. 6-7): " + ", ".join(f"{c['label']} {c['pcu']}" for c in classes)
                   + f". Valid when goods vehicles and buses are each not more than {hints['pcu_share_limit']['value']} %"
                     " of the approach volume (E6-17).")
        for m in sf.MOVEMENTS:
            with st.expander(f"{MOVEMENT_LABELS[m]}: vehicles per hour by class"):
                cols = st.columns(3)
                for n, cl in enumerate(classes):
                    _default(f"{p}cls_{m}_{cl['key']}", 0.0)
                    cols[n % 3].number_input(f"{cl['label']} (veh/h)", min_value=0.0, step=1.0,
                                             key=f"{p}cls_{m}_{cl['key']}")
    st.caption("Peak flow uses Eq. 6.1 (v = V / PHF) unless S1 is changed in the settings panel.")

    st.markdown("##### Bus stoppage")
    c = st.columns(3)
    for n, f in enumerate(("bus_stop_within_75m", "bus_bay", "buses_hinder_discharge")):
        c[n].checkbox(FLAG_LABELS[f], key=p + f)
    if ss[p + "bus_stop_within_75m"]:
        c = st.columns(3)
        number(p + "buses_per_hour", "buses_per_hour", 0.0, min_value=0.0, step=1.0, container=c[0])
        if policy["bus_blockage_time"] == "land_use_table_6G1":
            lu = {x["key"]: f"{x['label']} (tb {x['tb']} s)" for x in sf.land_uses()}
            c[1].selectbox("Land use (Table 6G.1)", [None, *lu], key=p + "land_use",
                           format_func=lambda k: "Select" if k is None else lu[k])
        elif policy["bus_blockage_time"] == "user_value":
            number(p + "bus_blockage_time", "bus_blockage_time", None, min_value=0.0, step=0.5, container=c[1])
        else:
            c[1].caption(f"tb = {hints['tb']['value']} s ({hints['tb']['source']}); change with S11.")

    st.markdown("##### Initial surge")
    c = st.columns(4)
    for n, f in enumerate(("anticipation_effect", "flare_effect")):
        c[n].checkbox(FLAG_LABELS[f], key=p + f)
    if ss[p + "flare_effect"] and policy["surge_method"] == "table_6_5":
        levels = {x["key"]: x["label"] for x in sf.surge_levels()}
        c[2].selectbox("Surge level (Table 6.5)", [None, *levels], key=p + "surge_level",
                       format_func=lambda k: "Select" if k is None else levels[k])
    if (ss[p + "flare_effect"] or ss[p + "anticipation_effect"]) and policy["surge_method"] == "annexure_6g":
        number(p + "surge_ratio", "surge_ratio", None, min_value=0.0, step=0.05, container=c[3])
    issues_here(issues, f"approach {ss[p + 'id']}")

    st.markdown("##### Movement groups (Table 6.4)")
    a_form = {k: ss.get(p + k) for k in sf.APPROACH_FLAGS}
    suggestion = sf.suggest_groups(a_form)
    c = st.columns([3, 2])
    c[0].caption("Table 6.4 pattern for these lane flags: "
                 + (" + ".join("".join(g) for g in suggestion) if suggestion else "none of the printed patterns; "
                    "enter the groups yourself."))
    if suggestion:
        c[1].button("Use this grouping", key=f"btn_groups_{j}", on_click=apply_suggested_groups, args=(j,))
    _default(p + "ngroups", 1)
    st.number_input("Number of movement groups", min_value=1, max_value=MAX_GROUPS, step=1, key=p + "ngroups")
    for k in range(ss[p + "ngroups"]):
        group_inputs(j, k, issues, policy)


def group_inputs(j: int, k: int, issues, policy) -> None:
    p = f"ap{j}_g{k}_"
    a = f"ap{j}_"
    phase_ids = [ss[f"ph{i}_id"] for i in range(ss["f_nphases"]) if f"ph{i}_id" in ss]
    new = sf.new_group(ss[a + "id"] if k == 0 else f"{ss[a + 'id']}-{k + 1}",
                       width=ss.get(a + "width") if k == 0 else None, phases=phase_ids[:1])
    for key in ("id", "width", "initial_queue", "wr", "bus_blockage_applies", "surge_duration", "movements",
                "phases"):
        _default(p + key, new[key])
    ss[p + "phases"] = [x for x in ss[p + "phases"] if x in phase_ids]
    if p + "effective_green" not in ss:
        ss[p + "effective_green"] = sf.prefill_g(form_from_state_phases(), {"phases": ss[p + "phases"]})
    hints = sf.manual_hints()
    with st.container(border=True):
        c = st.columns([1, 2, 1, 2])
        c[0].text_input("Group id", key=p + "id")
        c[1].multiselect("Movements", list(sf.MOVEMENTS), key=p + "movements", format_func=MOVEMENT_LABELS.get)
        number(p + "width", "group_width", new["width"], min_value=0.0, step=0.5, container=c[2])
        c[3].multiselect("Served by phase(s)", phase_ids, key=p + "phases")
        if ss[p + "movements"] == ["R"]:
            st.caption(f"Exclusive right-turn group width is a user input (S10). Annexure 6G mentions "
                       f"{hints['rt_width']['value']} m ({hints['rt_width']['source']}): a hint only.")
        c = st.columns(4)
        g_disabled = policy["effective_green"] == "G_minus_amber"
        number(p + "effective_green", "effective_green", None, min_value=0.0, step=1.0, container=c[0],
               disabled=g_disabled, placeholder="computed G - amber" if g_disabled else "required")
        pre = sf.prefill_g(form_from_state_phases(), {"phases": ss[p + "phases"]})
        if g_disabled:
            c[0].caption("S3: g computed as G - amber.")
        elif pre is not None:
            c[0].caption(f"G - amber = {pre:g} s" + ("" if ss.get(p + "effective_green") == pre
                                                    else " (value entered differs)"))
        number(p + "initial_queue", "initial_queue", 0.0, min_value=0.0, step=1.0, container=c[1])
        number(p + "wr", "wr", None, min_value=0.0, step=0.5, container=c[2],
               placeholder=f"blank = {hints['wr']['value']} m")
        if ss.get(a + "bus_stop_within_75m") and ss.get(a + "ngroups", 1) > 1:
            c[3].selectbox("Bus blockage applies to this group?", list(TRI), key=p + "bus_blockage_applies",
                           format_func=TRI.get, help="The manual does not say which group a bus stop affects.")
        if policy["surge_method"] == "annexure_6g" and (ss.get(a + "anticipation_effect")
                                                         or ss.get(a + "flare_effect")):
            number(p + "surge_duration", "surge_duration", None, min_value=0.0, step=0.5, container=c[3])
        issues_here(issues, f"group {ss[p + 'id']}")


def form_from_state_phases() -> dict[str, Any]:
    return {"phases": [{"id": ss[f"ph{i}_id"], "green": ss.get(f"ph{i}_green") or 0.0,
                        "amber": ss.get(f"ph{i}_amber") or 0.0, "all_red": ss.get(f"ph{i}_allred") or 0.0}
                       for i in range(ss["f_nphases"]) if f"ph{i}_id" in ss]}
