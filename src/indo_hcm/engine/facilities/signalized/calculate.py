"""Chapter 6 calculation: steps B2-B14 and B22-B23, and the orchestration of B1-B23.

No manual value is typed in this module: every coefficient, table and equation
is read from the reference-data registry (Step A).
"""

from __future__ import annotations

from indo_hcm.engine.common.flow import example_convention_volume, peak_flow_rate, to_pcu
from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.facilities.signalized import delay as dl
from indo_hcm.engine.facilities.signalized.inputs import SURGE_LEVELS, SignalizedInput, validate
from indo_hcm.engine.facilities.signalized.movement_groups import group_volume, record_grouping
from indo_hcm.engine.facilities.signalized.outputs import (
    ApproachResult,
    GroupResult,
    IntersectionResult,
    SignalizedResult,
)
from indo_hcm.engine.policy import DESCRIPTIONS, Chapter6Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, InputError, Issue, errors
from indo_hcm.refdata import registry

from typing import NamedTuple


class _Row(NamedTuple):
    approach: object
    group: object
    scope: str
    vals: dict


# --------------------------------------------------------------------------- B2-B4 volumes
def movement_flows(trace: StepTrace, a, policy: Chapter6Policy) -> dict[str, float]:
    pcu_table = registry.get("R6-02")
    factors = {k: e.pcu for k, e in pcu_table.by_key().items()}
    flows: dict[str, float] = {}
    eq1 = registry.get("Eq 6.1")
    for m in ("L", "T", "R"):
        if a.volumes_classified is not None:
            counts = a.volumes_classified.get(m)
            if counts is None:
                continue
            V = to_pcu(counts, factors)
            trace.add(step_id="B2", name=f"PCU volume, movement {m}", scope=f"approach {a.id}",
                      reference="Table 6.3", formula=r"V = \sum n_k \times PCU_k",
                      inputs=[TraceInput(f"n[{k}]", n, "veh/h", "user input") for k, n in counts.items()]
                      + [TraceInput(f"PCU[{k}]", factors[k], "-", pcu_table.id) for k in counts],
                      substituted=" + ".join(f"{fmt(n)} x {fmt(factors[k])}" for k, n in counts.items())
                      + f" = {fmt(V)}",
                      result=V, unit="PCU/h", source=pcu_table.source.cite(), refdata_ids=(pcu_table.id,))
        else:
            if m not in a.volumes_pcu:
                continue
            V = a.volumes_pcu[m]
        if policy.volume_basis == "eq_6_1":
            v = peak_flow_rate(V, a.phf)
            sub = f"{fmt(V)} / {fmt(a.phf)} = {fmt(v)}"
            notes, errata = (), ()
        else:
            v = example_convention_volume(V, a.phf)
            sub = f"{fmt(V)} x {fmt(a.phf)} = {fmt(v)}"
            notes = ("Example 6.10.1 convention (demand x PHF), NOT Eq. 6.1 as printed. "
                     "For reproducing the worked example only.",)
            errata = ("E6-01",)
        trace.add(step_id="B4", name=f"Peak flow rate, movement {m}", scope=f"approach {a.id}",
                  reference=eq1.id, formula=eq1.latex if policy.volume_basis == "eq_6_1" else r"v = V \times PHF",
                  inputs=[TraceInput("V", V, "PCU/h", "step B2" if a.volumes_classified else "user input"),
                          TraceInput("PHF", a.phf, "-", "user input")],
                  substituted=sub, result=v, unit="PCU/h", source=eq1.source.cite(), refdata_ids=(eq1.id,),
                  settings=(policy.tag("volume_basis"),), errata=errata, notes=notes)
        flows[m] = v
    return flows


def check_pcu_validity(trace: StepTrace, a) -> None:
    """B3: record the HCV and bus shares against the Table 6.3 validity note (warning raised in validate)."""
    if a.volumes_classified is None:
        return
    limit = registry.get("R6-03")
    total = sum(n for by in a.volumes_classified.values() for n in by.values())
    hcv = sum(by.get("HCV", 0) for by in a.volumes_classified.values())
    bus = sum(by.get("BUS", 0) for by in a.volumes_classified.values())
    shares = (hcv / total, bus / total) if total else (0.0, 0.0)
    ok = all(s * 100 <= limit.value for s in shares)
    trace.add(step_id="B3", name="PCU validity check", scope=f"approach {a.id}", reference="Table 6.3 note",
              formula=r"share_{HCV} \le 15\%,\ share_{Bus} \le 15\%",
              inputs=[TraceInput("HCV", hcv, "veh/h", "user input"), TraceInput("Bus", bus, "veh/h", "user input"),
                      TraceInput("total", total, "veh/h", "user input")],
              substituted=f"HCV {fmt(shares[0] * 100)} %, Bus {fmt(shares[1] * 100)} % (limit {limit.printed} %)",
              result="within validity" if ok else "outside validity", unit="-", source=limit.source.cite(),
              refdata_ids=(limit.id,), errata=("E6-17",),
              notes=("Footnote wording applied: 'not more than 15 %' is valid.",))


# --------------------------------------------------------------------------- B6-B10 saturation flow
def unit_base_saturation_flow(trace: StepTrace, scope: str, w: float) -> float:
    """B6, Eq. 6.2, using the printed pieces (R6-05)."""
    pw = registry.get("R6-05")
    chosen = None
    for p in pw.pieces:
        lo_ok = p.lower is None or w > p.lower or (w == p.lower and p.lower_inclusive)
        hi_ok = p.upper is None or w < p.upper or (w == p.upper and p.upper_inclusive)
        if lo_ok and hi_ok:
            chosen = p
            break
    if chosen is None:  # cannot happen with the printed pieces; guard against data edits
        raise CalculationError(Issue("E", "usf0", f"No Eq. 6.2 piece covers w = {w} m.", scope))
    usf0 = chosen.intercept + chosen.slope * w
    eq = registry.get("Eq 6.2")
    trace.add(step_id="B6", name="Unit base saturation flow USF0", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("w", w, "m", "user input")],
              substituted=f"piece '{chosen.printed}': {chosen.intercept_printed} + ({chosen.slope_printed}) x "
                          f"{fmt(w)} = {fmt(usf0)}",
              result=usf0, unit="PCU/h/m", source=eq.source.cite(), refdata_ids=(pw.id, eq.id))
    return usf0


def bus_blockage_time(a, policy: Chapter6Policy) -> tuple[float, str, str]:
    if policy.bus_blockage_time == "default_18s":
        c = registry.get("R6-06a")
        return c.value, c.id, f"tb = {c.printed} s (Sec. 6.6.1)"
    if policy.bus_blockage_time == "land_use_table_6G1":
        t = registry.get("R6-07")
        return t.value("tb", a.land_use), t.id, f"tb from Table 6G.1, {t.column_labels_as_printed[a.land_use]}"
    return a.bus_blockage_time, "user input", "tb entered by the user"


def bus_blockage_factor(trace: StepTrace, scope: str, a, g, policy: Chapter6Policy) -> float:
    """B7, Eq. 6.4 with the Table 6.6 / Sec. 6.6.1 conditions. w is the approach width (Eq. 6.4 legend)."""
    eq = registry.get("Eq 6.4")
    rule_main, rule_tbl = registry.get("R6-11g"), registry.get("R6-11a")
    reason = None
    if not a.bus_stop_within_75m:
        reason = "No bus stop within 75 m of the stop line (Sec. 6.6.1)."
    elif a.bus_bay:
        reason = "Exclusive bus bay present: factor taken as 1 (Sec. 6.6.1; Table 6.6)."
    elif not a.buses_hinder_discharge:
        reason = "Stopping buses do not hinder discharge during green: factor taken as 1 (Sec. 6.6.1; Table 6.6)."
    elif len(a.groups) > 1 and g.bus_blockage_applies is False:
        reason = "User stated bus blockage does not affect this movement group."
    elif a.buses_per_hour == 0:
        reason = "nB = 0."
    if reason:
        trace.add(step_id="B7", name="Bus blockage factor fbb", scope=scope, reference="Table 6.6",
                  formula=r"f_{bb} = 1", inputs=[], substituted=reason, result=1.0, unit="-",
                  source=rule_main.source.cite(), refdata_ids=(rule_main.id, rule_tbl.id), errata=("E6-12",))
        return 1.0
    w = a.width
    cap = registry.get("R6-06d")
    nB = min(a.buses_per_hour, cap.value)
    tb, tb_src, tb_note = bus_blockage_time(a, policy)
    bw, sph = registry.get("R6-06b"), registry.get("R6-06c")
    fbb = (w - bw.value * (tb * nB / sph.value)) / w
    notes = [tb_note, "w in Eq. 6.4 is the approach width, as its legend states."]
    if nB != a.buses_per_hour:
        notes.append(f"nB {fmt(a.buses_per_hour)} limited to {cap.printed} buses/h.")
    if fbb > 1:  # cannot occur for nB >= 0; kept as the printed requirement fbb <= 1
        notes.append("Requirement fbb <= 1 (Table 6.6).")
    trace.add(step_id="B7", name="Bus blockage factor fbb", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("w", w, "m", "user input"), TraceInput("tb", tb, "s", tb_src),
                      TraceInput("nB", nB, "buses/h", "user input"),
                      TraceInput("3", bw.value, "m", bw.id), TraceInput("3600", sph.value, "s/h", sph.id)],
              substituted=f"({fmt(w)} - {bw.printed} x ({fmt(tb)} x {fmt(nB)}/{sph.printed})) / {fmt(w)} = {fmt(fbb)}",
              result=fbb, unit="-", source=eq.source.cite(),
              refdata_ids=(eq.id, bw.id, sph.id, cap.id, tb_src if tb_src.startswith("R6") else eq.id),
              settings=(policy.tag("bus_blockage_time"),), notes=tuple(notes))
    return fbb


def right_turn_blockage_factor(trace: StepTrace, scope: str, a, g, flows: dict[str, float],
                               policy: Chapter6Policy) -> float:
    """B8, Eq. 6.5: applies to the through group when the approach has an exclusive right-turn phase
    but no exclusive right-turn lane (Sec. 6.5.4.1, 6.6.2; Table 6.6)."""
    eq = registry.get("Eq 6.5")
    minw = registry.get("R6-08b")
    rule = registry.get("R6-11b")
    reason = None
    if "T" not in g.movements:
        reason = "Group carries no through movement: fbr not applicable (Sec. 6.6.2)."
    elif not a.exclusive_right_phase:
        reason = "No exclusive right-turn phase: no right-turners stand waiting during the through green."
    elif a.exclusive_right_lane:
        reason = "Exclusive right-turning lane present: fbr = 1 (Table 6.6)."
    elif flows.get("R", 0) == 0:
        reason = "No right-turning vehicles: fbr = 1 (Table 6.6)."
    if reason:
        trace.add(step_id="B8", name="Right-turn blockage factor fbr", scope=scope, reference="Table 6.6",
                  formula=r"f_{br} = 1", inputs=[], substituted=reason, result=1.0, unit="-",
                  source=rule.source.cite(), refdata_ids=(rule.id,))
        return 1.0
    w = g.width
    applies = w >= minw.value if policy.fbr_width == "ge_7" else w > minw.value
    if not applies:
        trace.add(step_id="B8", name="Right-turn blockage factor fbr", scope=scope, reference=eq.id,
                  formula=eq.latex, inputs=[TraceInput("w", w, "m", "user input")],
                  substituted=f"w = {fmt(w)} m is below the width for which Eq. 6.5 is given; fbr = 1",
                  result=1.0, unit="-", source=minw.source.cite(), refdata_ids=(minw.id,),
                  settings=(policy.tag("fbr_width"),), errata=("E6-10",),
                  notes=("The manual gives no blockage factor below this width; none is applied. "
                         "Listed as an unresolved point in the Step B report.",))
        return 1.0
    wr_c = registry.get("R6-08a")
    wr, wr_src = (g.wr, "user input") if g.wr is not None else (wr_c.value, wr_c.id)
    fbr = (w - wr) / w
    trace.add(step_id="B8", name="Right-turn blockage factor fbr", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("w", w, "m", "user input"), TraceInput("wr", wr, "m", wr_src)],
              substituted=f"({fmt(w)} - {fmt(wr)}) / {fmt(w)} = {fmt(fbr)}", result=fbr, unit="-",
              source=eq.source.cite(), refdata_ids=(eq.id, wr_c.id, minw.id),
              settings=(policy.tag("fbr_width"),), errata=("E6-10",))
    return fbr


def initial_surge_factor(trace: StepTrace, scope: str, a, g, phases: dict, g_eff: float,
                         policy: Chapter6Policy) -> float:
    """B9: Table 6.5 (S7 default) or Annexure 6G Eq. 6G.5/6G.6."""
    if not (a.anticipation_effect or a.flare_effect):
        rule = registry.get("R6-11c")
        trace.add(step_id="B9", name="Initial surge factor fis", scope=scope, reference="Table 6.6",
                  formula=r"f_{is} = 1", inputs=[], substituted="No initial surge observed: fis = 1",
                  result=1.0, unit="-", source=rule.source.cite(), refdata_ids=(rule.id,))
        return 1.0
    if policy.surge_method == "table_6_5":
        tbl = registry.get("R6-09")
        if a.anticipation_effect and a.flare_effect:
            col = f"BOTH_{a.surge_level}"
        elif a.flare_effect:
            col = f"FLARE_{a.surge_level}"
        else:
            col = "ANTICIPATION"
        if policy.surge_green == "displayed_G":
            green, gsrc = phases[g.phases[0]].green, f"displayed G of phase {g.phases[0]}"
        else:
            green, gsrc = g_eff, "effective green g (step B11 input)"
        prefer = "later" if policy.surge_edge == "upper_band" else "earlier"
        match = find_band(green, tbl.bands, prefer)
        fis = tbl.value(match.band.label, col)
        notes = [f"Row '{match.band.printed}' s ({match.how}); column '{tbl.column_labels_as_printed[col]}'."]
        if match.how == "shared edge":
            notes.append(f"Green {fmt(green)} s is on a shared band edge: {policy.surge_edge} (S8).")
        trace.add(step_id="B9", name="Initial surge factor fis", scope=scope, reference="Table 6.5",
                  formula=r"f_{is} = \text{Table 6.5}(G, \text{effect}, S_R)",
                  inputs=[TraceInput("green", green, "s", gsrc), TraceInput("effect", col, "-", "user input")],
                  substituted=f"Table 6.5[{match.band.printed}, {col}] = {tbl.cells[(match.band.label, col)]}",
                  result=fis, unit="-", source=tbl.source.cite(),
                  refdata_ids=(tbl.id,) + ((SURGE_LEVELS[a.surge_level],) if a.surge_level else ()),
                  settings=(policy.tag("surge_method"), policy.tag("surge_green"), policy.tag("surge_edge")),
                  notes=tuple(notes))
        return fis
    TU, TR = g_eff, g.surge_duration
    if a.flare_effect and not a.anticipation_effect:
        eq = registry.get("Eq 6G.6")
        SR = a.surge_ratio
        fis = 1 + (TR / TU) * (SR - 1)
        sub = f"1 + ({fmt(TR)}/{fmt(TU)}) x ({fmt(SR)} - 1) = {fmt(fis)}"
        errata, notes = (), ()
    else:
        eq = registry.get("Eq 6G.5")
        if a.flare_effect:
            SR = a.surge_ratio
            errata, notes = (), ()
        else:
            SR = 1
            errata = ("E6-16",)
            notes = ("Anticipation only: SR takes a value of 1 (Annexure 6G.4; symbol missing in print, E6-16).",)
        fis = (TU + SR * TR) / TU
        sub = f"({fmt(TU)} + {fmt(SR)} x {fmt(TR)}) / {fmt(TU)} = {fmt(fis)}"
    trace.add(step_id="B9", name="Initial surge factor fis", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("TU", TU, "s", "effective green g"), TraceInput("TR", TR, "s", "user input"),
                      TraceInput("SR", SR, "-", "user input")],
              substituted=sub, result=fis, unit="-", source=eq.source.cite(), refdata_ids=(eq.id,),
              settings=(policy.tag("surge_method"),), errata=errata, notes=notes)
    return fis


def saturation_flow(trace: StepTrace, scope: str, w, usf0, fbb, fbr, fis) -> float:
    """B10, Eq. 6.3: SF = w x USF0 x fbb x fbr x fis."""
    eq = registry.get("Eq 6.3")
    sf = w * usf0 * fbb * fbr * fis
    trace.add(step_id="B10", name="Saturation flow SF", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("w", w, "m", "user input"), TraceInput("USF0", usf0, "PCU/h/m", "step B6"),
                      TraceInput("fbb", fbb, "-", "step B7"), TraceInput("fbr", fbr, "-", "step B8"),
                      TraceInput("fis", fis, "-", "step B9")],
              substituted=f"{fmt(w)} x {fmt(usf0)} x {fmt(fbb)} x {fmt(fbr)} x {fmt(fis)} = {fmt(sf)}",
              result=sf, unit="PCU/h", source=eq.source.cite(), refdata_ids=(eq.id,))
    return sf


# --------------------------------------------------------------------------- B11-B14
def effective_green(trace: StepTrace, scope: str, g, phases: dict, policy: Chapter6Policy) -> float:
    if policy.effective_green == "user_input":
        val, sub, src = g.effective_green, f"g = {fmt(g.effective_green)} s as entered", "user input"
    else:
        p = phases[g.phases[0]]
        val = p.green - p.amber
        sub, src = f"G - amber = {fmt(p.green)} - {fmt(p.amber)} = {fmt(val)}", f"phase {p.id}"
    trace.add(step_id="B11", name="Effective green g", scope=scope, reference="Eq 6.6 (legend)",
              formula=r"g", inputs=[TraceInput("g", val, "s", src)], substituted=sub, result=val, unit="s",
              source=registry.get("Eq 6.6").source.cite(), settings=(policy.tag("effective_green"),),
              notes=("The manual does not define effective green; both worked examples use G - amber.",))
    return val


def capacity(trace: StepTrace, scope: str, sf: float, g: float, C: float) -> float:
    """B11, Eq. 6.6: c = SF x g/C."""
    eq = registry.get("Eq 6.6")
    c = sf * g / C
    trace.add(step_id="B11", name="Capacity c", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("SF", sf, "PCU/h", "step B10"), TraceInput("g", g, "s", "step B11"),
                      TraceInput("C", C, "s", "user input")],
              substituted=f"{fmt(sf)} x {fmt(g)} / {fmt(C)} = {fmt(c)}", result=c, unit="PCU/h",
              source=eq.source.cite(), refdata_ids=(eq.id,), errata=("E6-13",), is_final=True)
    return c


def degree_of_saturation(trace: StepTrace, scope: str, v: float, c: float, settings, errata) -> float:
    """B12, Eq. 6.7: X = v/c."""
    eq = registry.get("Eq 6.7")
    X = v / c
    trace.add(step_id="B12", name="Degree of saturation X", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("v", v, "PCU/h", "step B5"), TraceInput("c", c, "PCU/h", "step B11")],
              substituted=f"{fmt(v)} / {fmt(c)} = {fmt(X)}", result=X, unit="-", source=eq.source.cite(),
              refdata_ids=(eq.id,), settings=settings, errata=errata, is_final=True)
    return X


def classify_los(trace: StepTrace, step_id: str, scope: str, value: float, table_id: str,
                 policy: Chapter6Policy, label: str, guide: bool = False) -> str:
    tbl = registry.get(table_id)
    prefer = "later" if policy.los_boundary == "worse" else "earlier"
    match = find_band(value, tbl.bands, prefer)
    notes = [f"Band printed '{match.band.printed}' ({match.how})."]
    if match.how != "inside":
        notes.append(f"Value on an unsigned boundary or in a gap: {policy.los_boundary} LOS applied (S6).")
    if guide:
        notes.append("Table 6.8 is provided by the manual 'as a guide' only; LOS by control delay (Table 6.7) "
                     "is the service measure.")
    trace.add(step_id=step_id, name=label, scope=scope, reference=tbl.source.item,
              formula=f"LOS = {tbl.source.item}({'v/c' if guide else 'd'})",
              inputs=[TraceInput("value", value, tbl.unit_of_bands, "earlier step")],
              substituted=f"{fmt(value)} -> {match.band.label}", result=match.band.label, unit="LOS",
              source=tbl.source.cite(), refdata_ids=(tbl.id,), settings=(policy.tag("los_boundary"),),
              errata=("E6-11",), notes=tuple(notes), is_final=True)
    return match.band.label


# --------------------------------------------------------------------------- orchestration
def analyze(inp: SignalizedInput, policy: Chapter6Policy | None = None) -> SignalizedResult:
    """Run Chapter 6 steps B1-B23. Raises InputError if inputs contain errors (E)."""
    policy = policy or Chapter6Policy()
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    C = inp.cycle_length
    T = inp.analysis_period if inp.analysis_period is not None else registry.get("R6-04").value
    phases = {p.id: p for p in inp.phases}
    vol_settings = (policy.tag("volume_basis"),)
    vol_errata = ("E6-01",) if policy.volume_basis == "example_convention" else ()

    rows = []  # (approach, group, scope, dict of values)
    for a in inp.approaches:
        record_grouping(trace, a, policy)
        check_pcu_validity(trace, a)
        flows = movement_flows(trace, a, policy)
        for g in a.groups:
            scope = f"group {g.id}"
            v = group_volume(trace, g, flows, a.id, vol_settings, vol_errata)
            usf0 = unit_base_saturation_flow(trace, scope, g.width)
            fbb = bus_blockage_factor(trace, scope, a, g, policy)
            fbr = right_turn_blockage_factor(trace, scope, a, g, flows, policy)
            g_eff = effective_green(trace, scope, g, phases, policy)
            fis = initial_surge_factor(trace, scope, a, g, phases, g_eff, policy)
            sf = saturation_flow(trace, scope, g.width, usf0, fbb, fbr, fis)
            c = capacity(trace, scope, sf, g_eff, C)
            X = degree_of_saturation(trace, scope, v, c, vol_settings, vol_errata)
            rows.append(_Row(a, g, scope, dict(v=v, usf0=usf0, fbb=fbb, fbr=fbr, fis=fis, sf=sf, g=g_eff, c=c, X=X)))

    # B13, B14 critical groups and XI
    crit, XI, xi_note, L, L_method = critical_vc(trace, inp, rows, C, policy)

    # B15-B19 delay per group
    c_int = sum(r.vals["c"] for r in rows)
    group_results: list[GroupResult] = []
    for a, g, scope, r in rows:
        if policy.delay_capacity == "movement_group":
            c_si, note = r["c"], "cSI = capacity of this movement group (S2 movement_group; reproduces both examples)."
        else:
            c_si, note = c_int, "cSI = sum of all movement-group capacities (S2 intersection; legend definition)."
        s2 = (policy.tag("delay_capacity"),)
        e2 = ("E6-02",)
        d1 = dl.uniform_delay(trace, scope, C, r["g"], r["X"])
        d2 = dl.incremental_delay(trace, scope, r["X"], T, c_si, s2, e2, note)
        t = dl.queue_duration(trace, scope, g.initial_queue, T, r["X"], c_si, s2, e2)
        try:
            u = dl.demand_parameter(trace, scope, g.initial_queue, T, r["X"], r["c"], t)
        except CalculationError:
            raise
        d3 = dl.initial_queue_delay(trace, scope, g.initial_queue, u, t, c_si, T, s2, e2)
        d = dl.control_delay(trace, scope, d1, d2, d3)
        los_d = classify_los(trace, "B22", scope, d, "R6-14", policy, "LOS by control delay")
        los_x = classify_los(trace, "B23", scope, r["X"], "R6-15", policy, "LOS by v/c (guide)", guide=True)
        group_results.append(GroupResult(
            approach_id=a.id, group_id=g.id, movements=g.movements, phases=g.phases, v=r["v"], w=g.width,
            usf0=r["usf0"], fbb=r["fbb"], fbr=r["fbr"], fis=r["fis"], sf=r["sf"], g=r["g"], g_over_c=r["g"] / C,
            capacity=r["c"], x=r["X"], flow_ratio=r["v"] / r["sf"], d1=d1,
            d1_adjusted=dl.adjusted_uniform_delay(d1), d2=d2, d3=d3, t=t, u=u, delay=d,
            los_delay=los_d, los_vc_guide=los_x))

    # B20 approach delay, B21 intersection delay, B22 LOS
    approach_results: list[ApproachResult] = []
    for a in inp.approaches:
        parts = [(gr.group_id, gr.delay, gr.v) for gr in group_results if gr.approach_id == a.id]
        scope = f"approach {a.id}"
        dA = dl.weighted_delay(trace, "B20", "Eq 6.15", scope, "Approach delay dA", parts, vol_settings, vol_errata)
        VA = sum(p[2] for p in parts)
        los = classify_los(trace, "B22", scope, dA, "R6-14", policy, "Approach LOS by control delay")
        approach_results.append(ApproachResult(a.id, VA, dA, los))
    parts = [(ar.approach_id, ar.delay, ar.volume) for ar in approach_results]
    dI = dl.weighted_delay(trace, "B21", "Eq 6.16", "intersection", "Intersection delay dI", parts,
                           vol_settings, vol_errata + ("E6-14",))
    los_i = classify_los(trace, "B22", "intersection", dI, "R6-14", policy, "Intersection LOS by control delay")
    inter = IntersectionResult(volume=sum(p[2] for p in parts), delay=dI, los=los_i, critical_vc=XI,
                               critical_vc_note=xi_note, critical_groups=tuple(crit), lost_time=L,
                               lost_time_method=L_method)
    used = trace.settings_used()
    return SignalizedResult(
        groups=group_results, approaches=approach_results, intersection=inter, trace=trace, issues=issues,
        policy=policy, refdata_version=registry.REFDATA_VERSION,
        interpretations={sid: f"{opt} - {DESCRIPTIONS[sid]}" for sid, opt in used.items()},
        errata_cited=trace.errata_cited())


def critical_vc(trace: StepTrace, inp: SignalizedInput, rows, C: float, policy: Chapter6Policy):
    """B13 (S5: highest v/SF per phase) and B14 (Eq. 6.8)."""
    crit: list[str] = []
    ratios = []
    g_of: dict[str, float] = {}
    for p in inp.phases:
        cands = [(r.group.id, r.vals["v"] / r.vals["sf"], r.vals["g"]) for r in rows if p.id in r.group.phases]
        if not cands:
            continue
        gid, ratio, g = max(cands, key=lambda cand: cand[1])
        crit.append(gid)
        ratios.append(ratio)
        g_of[gid] = g
        trace.add(step_id="B13", name="Critical movement group", scope=f"phase {p.id}", reference="Sec. 6.5.4.1",
                  formula=r"\max_i (v/SF)_i \text{ in the phase}",
                  inputs=[TraceInput(f"v/SF[{k}]", fr, "-", "steps B5, B10") for k, fr, _ in cands],
                  substituted=", ".join(f"{k}: {fmt(fr)}" for k, fr, _ in cands) + f" -> {gid}",
                  result=gid, unit="group", source=registry.get("R6-12").source.cite(),
                  settings=(policy.tag("critical_group"),),
                  notes=("Sec. 6.5.4.1 asks for critical flow ratios for each phase without a selection rule; "
                         "the highest v/SF is taken (S5, approved).",))
    # lost time
    if policy.lost_time == "user_input":
        L = inp.lost_time
        L_method = "user input" if L is not None else "not given"
    else:
        uniq = sorted(set(crit), key=crit.index)
        L = C - sum(g_of[gid] for gid in uniq)
        L_method = "C minus the sum of effective greens of the critical groups (S4 option)"
        trace.add(step_id="B14", name="Total lost time L", scope="intersection", reference="Eq 6.8 (legend)",
                  formula=r"L = C - \sum g_{critical}",
                  inputs=[TraceInput("C", C, "s", "user input")] + [TraceInput(f"g[{k}]", g_of[k], "s", "step B11")
                                                                   for k in uniq],
                  substituted=f"{fmt(C)} - ({' + '.join(fmt(g_of[k]) for k in uniq)}) = {fmt(L)}",
                  result=L, unit="s", source=registry.get("Eq 6.8").source.cite(),
                  settings=(policy.tag("lost_time"),),
                  notes=("The manual does not define how L is computed; this is the calculated option, "
                         "identified as such.",))
    eq = registry.get("Eq 6.8")
    if L is None:
        note = "XI not computed: total lost time L was not given (S4 user_input)."
        trace.add(step_id="B14", name="Critical v/c XI", scope="intersection", reference=eq.id, formula=eq.latex,
                  inputs=[], substituted=note, result=None, unit="-", source=eq.source.cite(),
                  settings=(policy.tag("lost_time"),))
        return crit, None, note, None, L_method
    XI = sum(ratios) * C / (C - L)
    trace.add(step_id="B14", name="Critical v/c XI", scope="intersection", reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("sum(v/SF)c", sum(ratios), "-", "step B13"), TraceInput("C", C, "s", "user input"),
                      TraceInput("L", L, "s", L_method)],
              substituted=f"{fmt(sum(ratios))} x {fmt(C)}/({fmt(C)} - {fmt(L)}) = {fmt(XI)}",
              result=XI, unit="-", source=eq.source.cite(), refdata_ids=(eq.id,),
              settings=(policy.tag("lost_time"), policy.tag("critical_group")), errata=("E6-13",), is_final=True)
    return crit, XI, f"L from {L_method}", L, L_method
