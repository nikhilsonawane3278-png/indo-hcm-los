"""Chapter 4 engine: interurban and urban expressways, basic segments (steps X1-X10)."""

from __future__ import annotations

import math

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.common.result import ChartSeries, FacilityResult, ResultTable
from indo_hcm.engine.facilities.expressway.inputs import ExpresswayInput, validate
from indo_hcm.engine.facilities.expressway.policy import APPROVED_DEFAULT, Chapter4Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import InputError, Issue, errors
from indo_hcm.refdata import ch04_registry as registry
from indo_hcm.refdata.ch04_expressways import DOWN, INTERURBAN, LEVEL, SE, UP, URBAN

SCOPE = "segment"
LOS_ORDER = ("A", "B", "C", "D", "E", "F")


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


def _v(rid: str) -> float:
    return registry.get(rid).value


# --------------------------------------------------------------------------- capacity and tables
def table_capacity(area: str, lanes: int) -> tuple[float, str, str]:
    """Base capacity for lanes per direction. Returns (capacity, how, refdata id)."""
    if area == INTERURBAN and lanes == 2:
        return _v("R4-03a"), "Table 4.2 (four-lane divided)", "R4-03a"
    if area == INTERURBAN and lanes == 2 + 1:
        return _v("R4-03b"), "Table 4.2 (six-lane divided)", "R4-03b"
    if area == URBAN and lanes == 2 + 2:
        return _v("R4-03c"), "Table 4.2 (eight-lane divided)", "R4-03c"
    rid = "R4-04a" if area == INTERURBAN else "R4-04b"
    return _v(rid) * lanes, f"lane capacity {fmt(_v(rid))} x {lanes} lanes (Sec. 4.5.2.1)", rid


def graded_capacity(area: str, lanes: int, grade: str) -> tuple[float, str, tuple[str, ...], bool]:
    """Capacity with the grade effect. Returns (capacity, how, ids, text-percent rule used)."""
    c, how, rid = table_capacity(area, lanes)
    if grade == LEVEL:
        return c, how, (rid,), False
    if area == INTERURBAN and lanes == 2 + 1:
        gid = "R4-07b" if grade == UP else "R4-07a"
        return _v(gid), f"Table 4.6 (six-lane interurban, {grade})", (rid, gid), False
    pid = "R4-06a" if grade == UP else "R4-06b"
    return c * (1 - _v(pid) / 100), f"{how} less {fmt(_v(pid))} % (Sec. 4.5.2.2)", (rid, pid), True


def los_tables(area: str, lanes: int) -> tuple[str | None, str, str]:
    """(density table id or None, v/c table id, note)."""
    if area == INTERURBAN and lanes == 2:
        return "R4-14", "R4-15", "Table 4.7"
    if area == INTERURBAN and lanes == 2 + 1:
        return "R4-16", "R4-17", "Table 4.8"
    if area == URBAN and lanes == 2 + 2:
        return "R4-18", "R4-19", "Table 4.9"
    vc = "R4-17" if area == INTERURBAN else "R4-19"
    return None, vc, f"{registry.get(vc).source.item} v/c (carriageway not in Tables 4.7-4.9, Sec. 4.7, D4-4)"


# --------------------------------------------------------------------------- flow
def _range(rv) -> tuple[float, float] | None:
    if rv.range_printed.strip() == "-":
        return None
    lo, hi = (float(x) for x in rv.range_printed.replace("–", "-").split("-"))
    return lo, hi


def pcu_values(inp: ExpresswayInput, policy: Chapter4Policy, vc_guess: float | None) -> dict[str, tuple[float, str]]:
    vs = registry.get("R4-08a" if inp.area == INTERURBAN else "R4-08b")
    out = {}
    for cls in inp.volumes:
        if cls in inp.site_pcu:
            out[cls] = (inp.site_pcu[cls], "site PCU (user input)")
            continue
        rv = vs.get(cls)
        rng = _range(rv)
        if policy.pcu_values == "median" or vc_guess is None or rng is None:
            out[cls] = (rv.value, f"Table 4.4 median ({vs.id})")
        elif vc_guess < _v("R4-09a"):
            out[cls] = (rng[1], f"Table 4.4 upper limit, v/c {fmt(vc_guess)} < {fmt(_v('R4-09a'))} (R4-09)")
        elif vc_guess < _v("R4-09b"):
            out[cls] = (rv.value, f"Table 4.4 median, v/c {fmt(vc_guess)} in 0.3-0.7 (R4-09)")
        elif vc_guess <= _v("R4-09c"):
            out[cls] = (rng[0], f"Table 4.4 lower limit, v/c {fmt(vc_guess)} in 0.7-0.9 (R4-09)")
        else:
            out[cls] = (rv.value, f"Table 4.4 median: v/c {fmt(vc_guess)} above 0.9 has no rule (E4-06)")
    return out


def flow_by_pcu(trace, inp, policy, capacity) -> float:
    vs = registry.get("R4-08a" if inp.area == INTERURBAN else "R4-08b")
    vols = {k: v for k, v in inp.volumes.items() if v}
    guess = None
    if policy.pcu_values == "vc_rule":
        med = sum(n * pcu_values(inp, Chapter4Policy(), None)[c][0] for c, n in vols.items())
        guess = med / capacity
    e = pcu_values(inp, policy, guess)
    q = sum(n * e[c][0] for c, n in vols.items())
    trace.add(step_id="X4", name="Flow in PCU (Table 4.4)", scope=SCOPE, reference="Table 4.4",
              formula="Q = \\sum_i N_i \\times PCU_i",
              inputs=[TraceInput(f"{c}: {fmt(n)} veh/h x PCU", e[c][0], "PCU", e[c][1]) for c, n in vols.items()],
              substituted=" + ".join(f"{fmt(n)} x {fmt(e[c][0])}" for c, n in vols.items()) + f" = {fmt(q)}",
              result=q, unit="PCU/h/direction", source=vs.source.cite(), refdata_ids=(vs.id, "R4-09"),
              settings=(policy.tag("flow_method"), policy.tag("pcu_values")),
              errata=("E4-06",) if policy.pcu_values == "vc_rule" else (),
              notes=((f"v/c with medians = {fmt(guess)} selects the PCU limit (one pass, S4-2).",) if guess is not None
                     else ()))
    return q


def stream_equivalency(trace, inp, policy) -> tuple[float, float]:
    se_key = (inp.area, inp.grade if inp.area == INTERURBAN else LEVEL)
    model = SE[se_key]
    vols = {k: v for k, v in inp.volumes.items() if v}
    n = sum(vols.values())
    shares = {k: v / n for k, v in vols.items()}
    se = model.constant
    parts = [model.constant_printed]
    for t in model.terms:
        x = 1 / n if t.variable == "1/n" else shares.get(t.variable[2:], 0.0)
        se += t.coefficient * x
        parts.append(f"{t.coefficient_printed} x {fmt(x)}")
    trace.add(step_id="X3", name="Stream equivalency factor", scope=SCOPE, reference=model.equation_id,
              formula=model.printed, inputs=[TraceInput("n", n, "veh/h", "user input"),
                                             *(TraceInput(f"p_{k}", s, "-", "N_i / n") for k, s in shares.items())],
              substituted=" + ".join(parts) + f" = {fmt(se)}", result=se, unit="PCU/veh", source=model.source.cite(),
              refdata_ids=(model.id,), settings=(policy.tag("flow_method"),), errata=("E4-05",),
              notes=("Proportions as fractions; the examples call them 'percentage composition' (E4-05).",))
    q = se * n
    trace.add(step_id="X4", name="Flow in PCU (Se)", scope=SCOPE, reference="Sec. 4.5.3.1", formula="Q = S_e \\times n",
              inputs=[TraceInput("Se", se, "PCU/veh", "X3"), TraceInput("n", n, "veh/h", "user input")],
              substituted=f"{fmt(se)} x {fmt(n)} = {fmt(q)}", result=q, unit="PCU/h/direction",
              source=model.source.cite(), refdata_ids=(model.id,), settings=(policy.tag("flow_method"),))
    return se, q


# --------------------------------------------------------------------------- LOS
def _los(trace, step_id, name, table_id, x, measure, origin, policy, final):
    t = registry.get(table_id)
    m = find_band(x, t.bands, "later" if policy.los_boundary == "worse" else "earlier")
    errata = tuple(e for e, on in (("E4-01", m.how != "inside"), ("E4-02", m.band.label == "F")) if on)
    trace.add(step_id=step_id, name=name, scope=SCOPE, reference=t.source.item, formula=f"LOS({measure})",
              inputs=[TraceInput(measure, x, t.unit_of_bands, origin)],
              substituted=f"{fmt(x)} -> band '{m.band.printed}' ({m.how}) -> LOS {m.band.label}", result=m.band.label,
              unit="LOS", source=t.source.cite(), refdata_ids=(t.id,),
              settings=(policy.tag("los_boundary"), policy.tag("los_f")), errata=errata,
              notes=((f"{measure} {fmt(x)} lies on a {m.how} of {t.source.item}; {policy.los_boundary} LOS taken "
                      "(S4-4).",) if m.how != "inside" else ()), is_final=final)
    return m.band.label


def _vc_upper(table_id: str, letter: str) -> float:
    return next(b.upper for b in registry.get(table_id).bands if b.label == letter)


# --------------------------------------------------------------------------- design analysis
def design(inp: ExpresswayInput, policy: Chapter4Policy, trace: StepTrace, issues: list[Issue]) -> FacilityResult:
    if inp.flow_input == "pcu":
        v = inp.flow_pcu
        trace.add(step_id="X2", name="Design flow (given)", scope=SCOPE, reference="Sec. 4.9.2", formula="V",
                  inputs=[TraceInput("V", v, "PCU/h/direction", "user input")], substituted=fmt(v), result=v,
                  unit="PCU/h/direction", source=_cite("R4-24"), refdata_ids=("R4-24",))
    else:
        v = inp.aadt * inp.k_factor * inp.d_factor
        trace.add(step_id="X2", name="Directional design hourly volume", scope=SCOPE, reference="Eq 4.16, Eq 4.17",
                  formula="DDHV = D \\times K \\times AADT",
                  inputs=[TraceInput("AADT", inp.aadt, "PCU/day", "user input"),
                          TraceInput("K", inp.k_factor, "-", "user input"),
                          TraceInput("D", inp.d_factor, "-", "user input")],
                  substituted=f"{fmt(inp.d_factor)} x {fmt(inp.k_factor)} x {fmt(inp.aadt)} = {fmt(v)}", result=v,
                  unit="PCU/h/direction", source=_cite("R4-22"), refdata_ids=("R4-22",))
    lanes = 2
    rows = []
    while True:
        cap, how, ids, _ = graded_capacity(inp.area, lanes, inp.grade)
        _, vc_id, tnote = los_tables(inp.area, lanes)
        x = _vc_upper(vc_id, inp.target_los)
        sv = x * cap
        rows.append((lanes, cap, x, sv, "yes" if v <= sv else "no"))
        trace.add(step_id="X8", name=f"Service volume for LOS {inp.target_los} with {lanes} lanes per direction",
                  scope=f"design {lanes} lanes", reference=registry.get(vc_id).source.item,
                  formula="SV = (v/c)_{max} \\times C",
                  inputs=[TraceInput("C", cap, "PCU/h/direction", how), TraceInput("(v/c) max", x, "-", tnote)],
                  substituted=f"{fmt(x)} x {fmt(cap)} = {fmt(sv)} {'>=' if v <= sv else '<'} V = {fmt(v)}",
                  result=sv, unit="PCU/h/direction", source=registry.get(vc_id).source.cite(),
                  refdata_ids=(*ids, vc_id), settings=(policy.tag("other_width_vc_table"),),
                  errata=("E4-07",) if "D4-4" in tnote else ())
        if v <= sv:
            break
        lanes += 1
    lane_cap = _v("R4-04a" if inp.area == INTERURBAN else "R4-04b")
    required = v / x
    manual_lanes = math.ceil(required / lane_cap)
    trace.add(step_id="X9", name="Lanes required per direction", scope=SCOPE, reference="Sec. 4.9.2",
              formula="lanes = \\lceil (V / (v/c)_{max}) / C_{lane} \\rceil",
              inputs=[TraceInput("V", v, "PCU/h/direction", "X2"), TraceInput("(v/c) max", x, "-", "X8"),
                      TraceInput("lane capacity", lane_cap, "PCU/h/lane", "Table 4.2")],
              substituted=f"{fmt(v)} / {fmt(x)} = {fmt(required)}; / {fmt(lane_cap)} = {fmt(required / lane_cap)} -> "
                          f"{manual_lanes}; service-volume check -> {lanes}",
              result=lanes, unit="lanes/direction", source=_cite("R4-24"), refdata_ids=("R4-24", "R4-04a", "R4-04b"),
              notes=("Lanes = smallest number whose LOS service volume (upper v/c of the target LOS in the table for "
                     "that carriageway x capacity) carries V. The manual's quick rule (required capacity / lane "
                     f"capacity, rounded up) gives {manual_lanes}.",), is_final=True)
    headline = {"Lanes required per direction": lanes, "Design flow V (PCU/h/direction)": v,
                f"Target LOS": inp.target_los, "Required capacity V/(v/c)": required,
                "Lanes by the quick rule": manual_lanes}
    return FacilityResult(
        chapter=registry.get("R4-02").source.chapter, facility="expressway", los=inp.target_los,
        primary_measure=f"Lanes required for LOS {inp.target_los}", primary_value=lanes, headline=headline,
        tables=[ResultTable("Lanes tried", ("Lanes per direction", "Capacity (PCU/h/direction)", "(v/c) max",
                                            "Service volume (PCU/h/direction)", "Carries V"), tuple(rows))],
        trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 4 (Expressways) only",
        los_note=f"Design for LOS {inp.target_los}: the LOS shown is the target met by the lanes found.",
        charts=[ChartSeries("lanes", "Service volume by number of lanes", "Lanes per direction", "PCU/h/direction",
                            tuple(str(lane) for lane, *_ in rows), tuple(sv for *_, sv, _ok in rows), "",
                            "Service volume for the target LOS against the design flow.",
                            tuple(v for _ in rows), "Design flow V", f"Service volume LOS {inp.target_los}")],
        values={"v": v, "lanes": lanes, "required_capacity": required, "manual_lanes": manual_lanes,
                "vc_target": x, "rows": rows})


# --------------------------------------------------------------------------- operational analysis
def analyze(inp: ExpresswayInput, policy: Chapter4Policy = APPROVED_DEFAULT) -> FacilityResult:
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    trace.add(step_id="X1", name="Expressway type, lanes and grade", scope=SCOPE, reference="Sec. 4.3, Sec. 4.4",
              formula="-", inputs=[TraceInput("area", inp.area, "-", "user input"),
                                   TraceInput("lanes per direction", inp.lanes, "-", "user input"),
                                   TraceInput("grade", inp.grade, "-", "user input"),
                                   TraceInput("analysis", inp.analysis, "-", "user input")],
              substituted=f"{len([i for i in issues if i.severity == 'W'])} warning(s)",
              result=f"{inp.area.lower()} expressway", unit="-", source=_cite("R4-02"),
              refdata_ids=("R4-02", *(f"R4-01{c}" for c in "abcdefghi")))
    if inp.analysis == "design":
        return design(inp, policy, trace, issues)
    cap, how, ids, text_rule = graded_capacity(inp.area, inp.lanes, inp.grade)
    if text_rule and inp.area == INTERURBAN:
        issues.append(Issue("W", "grade_text_rule", "Grade capacity for this carriageway uses the Sec. 4.5.2.2 "
                            "percentages (Table 4.6 covers six-lane interurban only).", SCOPE, "grade",
                            _cite("R4-06a"), ("E4-03", "E4-14")))
    trace.add(step_id="X5", name="Capacity", scope=SCOPE, reference="Table 4.2 / Table 4.6", formula="C",
              inputs=[TraceInput("lanes", inp.lanes, "lanes/direction", "user input"),
                      TraceInput("grade", inp.grade, "-", "user input")],
              substituted=f"{how} = {fmt(cap)}", result=cap, unit="PCU/h/direction", source=_cite(ids[-1]),
              refdata_ids=ids + (("R4-05",) if "lane capacity" in how else ()), settings=(policy.tag("grade_capacity"),),
              errata=(("E4-03", "E4-14") if text_rule else ()) + (("E4-13",) if inp.grade == LEVEL else ()),
              is_final=True)
    se = None
    if inp.flow_input == "pcu":
        q = inp.flow_pcu
        trace.add(step_id="X4", name="Flow in PCU (given)", scope=SCOPE, reference="Sec. 4.5.3", formula="Q",
                  inputs=[TraceInput("Q", q, "PCU/h/direction", "user input")], substituted=fmt(q), result=q,
                  unit="PCU/h/direction", source=_cite("R4-21"), refdata_ids=("R4-21",))
    elif policy.flow_method == "se":
        se, q = stream_equivalency(trace, inp, policy)
    else:
        q = flow_by_pcu(trace, inp, policy, cap)
    dens_id, vc_id, tnote = los_tables(inp.area, inp.lanes)
    density = None
    if inp.sms is not None:
        density = q / inp.sms
        trace.add(step_id="X6", name="Density", scope=SCOPE, reference="Sec. 4.7, Annexure 4E", formula="K = Q / V",
                  inputs=[TraceInput("Q", q, "PCU/h/direction", "X4"), TraceInput("V", inp.sms, "km/h", "user input")],
                  substituted=f"{fmt(q)} / {fmt(inp.sms)} = {fmt(density)}", result=density, unit="PCU/km/direction",
                  source=_cite("R4-21"), refdata_ids=("R4-21",))
    vc = q / cap
    trace.add(step_id="X7", name="Volume to capacity ratio", scope=SCOPE, reference="Sec. 4.7", formula="v/c = Q / C",
              inputs=[TraceInput("Q", q, "PCU/h/direction", "X4"), TraceInput("C", cap, "PCU/h/direction", "X5")],
              substituted=f"{fmt(q)} / {fmt(cap)} = {fmt(vc)}", result=vc, unit="-", source=_cite(vc_id),
              refdata_ids=(vc_id,))
    use_density = policy.los_measure == "density" and density is not None and dens_id is not None
    if dens_id is None:
        issues.append(Issue("W", "other_carriageway", f"No LOS table for this carriageway: LOS from {tnote}.", SCOPE,
                            "lanes", _cite("R4-20"), ("E4-07",)))
    los_k = _los(trace, "X8", "LOS by density", dens_id, density, "density", "X6", policy, use_density) \
        if density is not None and dens_id is not None else None
    los_vc = _los(trace, "X9", "LOS by v/c", vc_id, vc, "v/c", "X7", policy, not use_density)
    los = los_k if use_density else los_vc
    sv = [(b.label, b.upper * cap) for b in registry.get(vc_id).bands if b.upper is not None]
    trace.add(step_id="X10", name="Service volumes and spare capacity", scope=SCOPE,
              reference=registry.get(vc_id).source.item, formula="SV = (v/c)_{max} \\times C; spare = C - Q",
              inputs=[TraceInput("C", cap, "PCU/h/direction", "X5"), TraceInput("Q", q, "PCU/h/direction", "X4")],
              substituted="; ".join(f"{k}: {fmt(x)}" for k, x in sv) + f"; spare {fmt(cap - q)}",
              result=cap - q, unit="PCU/h/direction", source=_cite(vc_id), refdata_ids=(vc_id,))
    headline = {"LOS": los, "LOS measure": "density" if use_density else "v/c", "Flow Q (PCU/h/direction)": q,
                "Capacity C (PCU/h/direction)": cap, "v/c": vc, "Density (PCU/km/direction)": density,
                "Spare capacity (PCU/h/direction)": cap - q}
    rows = [("Capacity C", cap, "PCU/h/direction")] + ([("Stream equivalency factor Se", se, "PCU/veh")]
                                                       if se is not None else [])
    rows += [("Flow Q", q, "PCU/h/direction"), ("v/c", vc, "-"), ("LOS by v/c", los_vc, "")]
    rows += [("Density K", density, "PCU/km/direction"), ("LOS by density", los_k, "")] if density is not None else []
    charts = [ChartSeries("vc", f"v/c with {registry.get(vc_id).source.item} LOS bands", "Segment", "v/c",
                          (inp.name or "segment",), (vc,), vc_id, f"Bands: {_cite(vc_id)}.")]
    if los_k is not None:
        charts.insert(0, ChartSeries("density", f"Density with {registry.get(dens_id).source.item} LOS bands",
                                     "Segment", "Density (PCU/km/direction)", (inp.name or "segment",), (density,),
                                     dens_id, f"Bands: {_cite(dens_id)}. F is above the printed E row (Annexure 4F, "
                                              "E4-02)."))
    return FacilityResult(
        chapter=registry.get("R4-02").source.chapter, facility="expressway", los=los,
        primary_measure=f"LOS by {'density' if use_density else 'v/c'} ({tnote})",
        primary_value=density if use_density else vc, headline=headline,
        tables=[ResultTable("Segment results", ("Measure", "Value", "Unit"), tuple(rows)),
                ResultTable("Service volumes (upper v/c of each LOS x C)", ("LOS", "Service volume (PCU/h/direction)"),
                            tuple(sv))],
        trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 4 (Expressways) only",
        los_note="LOS from density (Sec. 4.7); v/c LOS shown as a check." if use_density else
                 "LOS from v/c (no space mean speed, carriageway not in Tables 4.7-4.9, or S4-5 = v/c).",
        charts=charts, values={"se": se, "q": q, "c": cap, "vc": vc, "density": density, "los_density": los_k,
                               "los_vc": los_vc, "los": los, "spare": cap - q})
