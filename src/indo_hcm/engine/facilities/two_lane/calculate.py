"""Chapter 2 engine: single lane, intermediate lane and two lane interurban roads (steps T1-T10)."""

from __future__ import annotations

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.common.result import ChartSeries, FacilityResult, ResultTable
from indo_hcm.engine.facilities.two_lane.inputs import TwoLaneInput, validate
from indo_hcm.engine.facilities.two_lane.policy import APPROVED_DEFAULT, Chapter2Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, InputError, Issue, errors
from indo_hcm.refdata import ch02_registry as registry
from indo_hcm.refdata.ch02_two_lane import (BASE_CAPACITY, CAP_IRI, COMPOSITION, HILL_CAPACITY, HILL_SPEED, LOS_DAILY,
                                            LOS_NFPC, LOS_VC_SINGLE, LOS_VC_TWO, NF_EXPONENT, NF_MODEL, NMT, PCU, SE,
                                            SHOULDER, SINGLE, SPLIT, TWO, VOS_IRI, WIDTH)

SCOPE = "segment"


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


def _label(t: str) -> str:
    return t.replace("_", " ").lower()


# --------------------------------------------------------------------------- PCU
def interpolated_pcu(cls: str, share_pct: float, group: str) -> tuple[float, str, bool]:
    """Table 2.4 PCU at a composition share (Eq 2.24). Returns (pcu, how, outside range)."""
    lo, hi = PCU.value(cls, f"{group}_low"), PCU.value(cls, f"{group}_high")
    if lo is None:
        return PCU.value(cls, f"{group}_median"), "Table 2.4 single value (no range printed)", False
    a, b = COMPOSITION.value(cls, f"{group}_a"), COMPOSITION.value(cls, f"{group}_b")
    start, end = (hi, lo) if cls == "TW" else (lo, hi)  # two-wheelers: PCU falls as their share rises (E2-05)
    if lo == hi:
        return lo, "Table 2.4 (single value)", False
    if share_pct <= a:
        return start, f"{fmt(share_pct)} % <= a = {fmt(a)} %: limiting PCU {fmt(start)} (E2-06)", share_pct < a
    if share_pct >= b:
        return end, f"{fmt(share_pct)} % >= b = {fmt(b)} %: limiting PCU {fmt(end)} (E2-06)", share_pct > b
    y = start + (end - start) / (b - a) * (share_pct - a)
    return y, (f"{fmt(start)} + ({fmt(end)} - {fmt(start)}) / ({fmt(b)} - {fmt(a)}) x ({fmt(share_pct)} - {fmt(a)}) "
               f"= {fmt(y)} (Eq 2.24)"), False


def flow_by_pcu(trace, inp, policy) -> float:
    group = "SL" if inp.road_type == SINGLE else "TL"
    vols = {k: v for k, v in inp.volumes.items() if v}
    n = sum(vols.values())
    e = {}
    for c, v in vols.items():
        if c in inp.site_pcu:
            e[c] = (inp.site_pcu[c], "site PCU (user input)")
        elif policy.flow_method == "pcu_median":
            e[c] = (PCU.value(c, f"{group}_median"), "Table 2.4 median")
        else:
            pcu, how, _ = interpolated_pcu(c, v / n * 100, group)
            e[c] = (pcu, how)
    q = sum(v * e[c][0] for c, v in vols.items())
    trace.add(step_id="T3", name="Two-way flow in PCU (Table 2.4)", scope=SCOPE,
              reference="Table 2.4, Table 2.5, Eq 2.24", formula="Q = \\sum_i N_i \\times PCU_i",
              inputs=[TraceInput(f"{c}: {fmt(v)} veh/h ({fmt(v / n * 100)} %)", e[c][0], "PCU", e[c][1])
                      for c, v in vols.items()],
              substituted=" + ".join(f"{fmt(v)} x {fmt(e[c][0])}" for c, v in vols.items()) + f" = {fmt(q)}",
              result=q, unit="PCU/h (two-way)", source=PCU.source.cite(), refdata_ids=(PCU.id, COMPOSITION.id, "R2-05"),
              settings=(policy.tag("flow_method"), policy.tag("composition_outside_range")),
              errata=("E2-05", "E2-06") if policy.flow_method == "pcu_interpolated" else (),
              notes=("Composition = share of each type in the total two-way volume (D2-1).",))
    return q


def flow_by_se(trace, inp, policy, issues) -> tuple[float, float]:
    model = SE[inp.road_type]
    group = "SL" if inp.road_type == SINGLE else "TL"
    vols = {k: v for k, v in inp.volumes.items() if v}
    in_model = {t.variable[2:] for t in model.terms if t.variable.startswith("p_")} | {"SC"}
    outside = {c: v for c, v in vols.items() if c not in in_model}
    inside = {c: v for c, v in vols.items() if c in in_model}
    n = sum(inside.values())
    se = model.constant
    parts = [model.constant_printed]
    for t in model.terms:
        x = 1 / n if t.variable == "1/N" else inside.get(t.variable[2:], 0.0) / n
        se += t.coefficient * x
        parts.append(f"{t.coefficient_printed} x {fmt(x)}")
    trace.add(step_id="T2", name="Stream equivalency factor", scope=SCOPE, reference=model.equation_id,
              formula=model.printed, inputs=[TraceInput("N", n, "veh/h", "user input (types in the model)")],
              substituted=" + ".join(parts) + f" = {fmt(se)}", result=se, unit="PCU/veh", source=model.source.cite(),
              refdata_ids=(model.id,), settings=(policy.tag("flow_method"),), errata=("E2-13",) if outside else ())
    extra = {c: (inp.site_pcu.get(c) or PCU.value(c, f"{group}_median")) * v for c, v in outside.items()}
    if any(c not in NMT for c in outside):
        issues.append(Issue("W", "se_missing_type", "Types without an Se term (" + ", ".join(
            sorted(c for c in outside if c not in NMT)) + ") are added with their Table 2.4 median PCU (E2-13).",
            SCOPE, "volumes", model.source.cite(), ("E2-13",)))
    q = se * n + sum(extra.values())
    trace.add(step_id="T3", name="Two-way flow in PCU (Se)", scope=SCOPE, reference="Eq 2.5, Sec. 2.8",
              formula="Q = S_e \\times N + \\sum_{other} N_i PCU_i",
              inputs=[TraceInput("Se", se, "PCU/veh", "T2"), TraceInput("N", n, "veh/h", "user input")] +
                     [TraceInput(f"{c} (Table 2.4)", x, "PCU/h", "R2-08") for c, x in extra.items()],
              substituted=f"{fmt(se)} x {fmt(n)}" + "".join(f" + {fmt(x)}" for x in extra.values()) + f" = {fmt(q)}",
              result=q, unit="PCU/h (two-way)", source=model.source.cite(),
              refdata_ids=(model.id,) + (("R2-08", PCU.id) if extra else ()))
    return se, q


# --------------------------------------------------------------------------- capacity
def _lin(model, x):
    return model.constant + model.terms[0].coefficient * x


def base_capacity(trace, inp, issues) -> tuple[float, str, bool]:
    """Returns (capacity, how, paved shoulder already in the relation)."""
    b = inp.capacity_basis
    if b == "given":
        c = inp.base_capacity
        trace.add(step_id="T4", name="Base capacity (given)", scope=SCOPE, reference="Sec. 2.9", formula="C_0",
                  inputs=[TraceInput("C0", c, "PCU/h", "user input")], substituted=fmt(c), result=c,
                  unit="PCU/h (two-way)", source=_cite("R2-01"), refdata_ids=("R2-01",))
        return c, "given", False
    if b == "hill":
        v = HILL_SPEED.constant + HILL_SPEED.coefficient("GR") * inp.gradient + HILL_SPEED.coefficient("CU") * \
            inp.curvature
        trace.add(step_id="T4a", name="Operating speed on hill road", scope=SCOPE, reference="Eq 2.13",
                  formula=HILL_SPEED.printed, inputs=[TraceInput("gradient", inp.gradient, "%", "user input"),
                                                      TraceInput("curvature", inp.curvature, "deg/km", "user input")],
                  substituted=f"70.6 - 1.84 x {fmt(inp.gradient)} - 0.026 x {fmt(inp.curvature)} = {fmt(v)}",
                  result=v, unit="km/h", source=HILL_SPEED.source.cite(), refdata_ids=(HILL_SPEED.id,),
                  errata=("E2-12",))
        c = _lin(HILL_CAPACITY, v)
        trace.add(step_id="T4", name="Capacity of hill road", scope=SCOPE, reference="Eq 2.14",
                  formula=HILL_CAPACITY.printed, inputs=[TraceInput("VOS", v, "km/h", "T4a")],
                  substituted=f"23.6 x {fmt(v)} + 167 = {fmt(c)}", result=c, unit="PCU/h (two-way)",
                  source=HILL_CAPACITY.source.cite(), refdata_ids=(HILL_CAPACITY.id,), errata=("E2-12",))
        return c, "Eq 2.13/2.14", False
    if b == "roughness":
        key = (inp.road_type, inp.road_type == TWO and inp.paved_shoulder > 0)
        m = CAP_IRI[key]
        c = _lin(m, inp.iri)
        trace.add(step_id="T4", name="Capacity from roughness", scope=SCOPE, reference=m.equation_id,
                  formula=m.printed, inputs=[TraceInput("IRI", inp.iri, "m/km", "user input")],
                  substituted=f"{m.constant_printed} + ({m.terms[0].coefficient_printed}) x {fmt(inp.iri)} = {fmt(c)}",
                  result=c, unit="PCU/h (two-way)", source=m.source.cite(), refdata_ids=(m.id,),
                  settings=(), notes=("Paved shoulder effect is inside Eq 2.17/2.18; fps not applied (S2-3).",)
                  if inp.road_type == TWO else ())
        return c, m.equation_id, inp.road_type == TWO
    vos = inp.operating_speed
    if b == "operating_speed_from_iri":
        m = VOS_IRI[inp.road_type]
        vos = _lin(m, inp.iri)
        trace.add(step_id="T4a", name="Operating speed from roughness", scope=SCOPE, reference=m.equation_id,
                  formula=m.printed, inputs=[TraceInput("IRI", inp.iri, "m/km", "user input")],
                  substituted=f"{m.constant_printed} - {m.terms[0].coefficient_printed[1:]} x {fmt(inp.iri)} = "
                              f"{fmt(vos)}", result=vos, unit="km/h", source=m.source.cite(), refdata_ids=(m.id,))
    m = BASE_CAPACITY[inp.road_type]
    c = _lin(m, vos)
    trace.add(step_id="T4", name="Base capacity from operating speed", scope=SCOPE, reference=m.equation_id,
              formula=m.printed, inputs=[TraceInput("VOS", vos, "km/h", "user input" if b == "operating_speed" else
                                                    "T4a")],
              substituted=f"{m.constant_printed} + {m.terms[0].coefficient_printed} x {fmt(vos)} = {fmt(c)}", result=c,
              unit="PCU/h (two-way)", source=m.source.cite(), refdata_ids=(m.id,))
    return c, m.equation_id, False


def table_factor(table, x: float, policy, what: str) -> tuple[float, str]:
    pts = [(float(col), table.value("factor", col)) for col in table.columns]
    if not pts[0][0] <= x <= pts[-1][0]:
        raise CalculationError(Issue("E", "factor_range", f"{what} {fmt(x)} is outside {table.source.item} "
                                     f"({fmt(pts[0][0])}-{fmt(pts[-1][0])}); no extrapolation (S2-4, E2-04).", SCOPE,
                                     what, table.source.cite(), ("E2-04",)))
    for (x0, f0), (x1, f1) in zip(pts, pts[1:]):
        if x0 <= x <= x1:
            if x == x0:
                return f0, f"tabulated at {fmt(x0)}"
            if x == x1:
                return f1, f"tabulated at {fmt(x1)}"
            if policy.factor_interpolation == "lower_point":
                return f0, f"lower tabulated point {fmt(x0)} (S2-4)"
            f = f0 + (f1 - f0) * (x - x0) / (x1 - x0)
            return f, f"interpolated between {fmt(x0)} ({fmt(f0)}) and {fmt(x1)} ({fmt(f1)})"
    raise AssertionError("unreachable")


def base_width(road_type: str) -> float:
    t = WIDTH[road_type]
    return next(float(c) for c in t.columns if t.value("factor", c) == 1)


def adjusted_capacity(trace, inp, policy, c0, shoulder_inside) -> tuple[float, dict]:
    width = inp.width if inp.width is not None else base_width(inp.road_type)
    fw, how_w = table_factor(WIDTH[inp.road_type], width, policy, "width")
    if inp.road_type == TWO and not shoulder_inside:
        fps, how_s = table_factor(SHOULDER, inp.paved_shoulder, policy, "paved_shoulder")
    else:
        fps, how_s = 1.0, ("in Eq 2.17/2.18" if shoulder_inside else "not applicable (two lane only)")
    split = inp.split if inp.split is not None else float(SPLIT.columns[0])
    fds, how_d = table_factor(SPLIT, split, policy, "split")
    c = c0 * fw * fps * fds
    trace.add(step_id="T5", name="Adjusted capacity", scope=SCOPE, reference="Sec. 2.10, Tables 2.6-2.8",
              formula="C = C_0 \\times f_w \\times f_{ps} \\times f_{ds}",
              inputs=[TraceInput("C0", c0, "PCU/h", "T4"), TraceInput(f"fw (width {fmt(width)} m)", fw, "-", how_w),
                      TraceInput(f"fps (paved shoulder {fmt(inp.paved_shoulder)} m)", fps, "-", how_s),
                      TraceInput(f"fds (split {fmt(split)} %)", fds, "-", how_d)],
              substituted=f"{fmt(c0)} x {fmt(fw)} x {fmt(fps)} x {fmt(fds)} = {fmt(c)}", result=c,
              unit="PCU/h (two-way)", source=_cite("R2-26"),
              refdata_ids=("R2-26", WIDTH[inp.road_type].id, SPLIT.id) + ((SHOULDER.id,) if inp.road_type == TWO else ()),
              settings=(policy.tag("factor_combination"), policy.tag("factor_interpolation")), errata=("E2-03", "E2-04"),
              is_final=True)
    return c, {"fw": fw, "fps": fps, "fds": fds, "width": width}


# --------------------------------------------------------------------------- LOS
def _los(trace, step_id, name, table, x, measure, origin, policy, final):
    m = find_band(x, table.bands, "later" if policy.los_boundary == "worse" else "earlier")
    trace.add(step_id=step_id, name=name, scope=SCOPE, reference=table.source.item, formula=f"LOS({measure})",
              inputs=[TraceInput(measure, x, table.unit_of_bands, origin)],
              substituted=f"{fmt(x)} -> band '{m.band.printed}' ({m.how}) -> LOS {m.band.label}", result=m.band.label,
              unit="LOS", source=table.source.cite(), refdata_ids=(table.id,), settings=(policy.tag("los_boundary"),),
              errata=("E2-07",) if m.how != "inside" else (), is_final=final)
    return m.band.label


def analyze(inp: TwoLaneInput, policy: Chapter2Policy = APPROVED_DEFAULT) -> FacilityResult:
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    trace.add(step_id="T1", name="Road type", scope=SCOPE, reference="Sec. 2.3", formula="-",
              inputs=[TraceInput("road type", _label(inp.road_type), "-", "user input"),
                      TraceInput("capacity basis", inp.capacity_basis, "-", "user input")],
              substituted=f"{len([i for i in issues if i.severity == 'W'])} warning(s)", result=_label(inp.road_type),
              unit="-", source=_cite("R2-01"), refdata_ids=("R2-01", "R2-02"))
    se = None
    if inp.flow_input == "pcu":
        q = inp.flow_pcu
        trace.add(step_id="T3", name="Two-way flow in PCU (given)", scope=SCOPE, reference="Sec. 2.7", formula="Q",
                  inputs=[TraceInput("Q", q, "PCU/h", "user input")], substituted=fmt(q), result=q,
                  unit="PCU/h (two-way)", source=PCU.source.cite(), refdata_ids=(PCU.id,))
    elif policy.flow_method == "se":
        se, q = flow_by_se(trace, inp, policy, issues)
    else:
        q = flow_by_pcu(trace, inp, policy)
    c0, basis, shoulder_inside = base_capacity(trace, inp, issues)
    c, f = adjusted_capacity(trace, inp, policy, c0, shoulder_inside)
    vc = q / c
    trace.add(step_id="T6", name="Volume to capacity ratio", scope=SCOPE, reference="Sec. 2.11", formula="v/c = Q / C",
              inputs=[TraceInput("Q", q, "PCU/h", "T3"), TraceInput("C", c, "PCU/h", "T5")],
              substituted=f"{fmt(q)} / {fmt(c)} = {fmt(vc)}", result=vc, unit="-", source=_cite("R2-34"),
              refdata_ids=("R2-34",))
    nf = nfpc = los_nfpc = daily = los_daily = None
    if inp.road_type == SINGLE:
        los_vc = _los(trace, "T9", "LOS by v/c (single lane)", LOS_VC_SINGLE, vc, "v/c", "T6", policy, True)
        los, measure = los_vc, "v/c (Table 2.10)"
    else:
        nf = NF_MODEL.terms[0].coefficient * q ** NF_EXPONENT.value
        trace.add(step_id="T7", name="Number of followers", scope=SCOPE, reference="Exec. Summary Eq 5",
                  formula="NF = 1.1742 \\times Q^{0.9306}", inputs=[TraceInput("Q", q, "PCU/h (two-way)", "T3")],
                  substituted=f"1.1742 x {fmt(q)}^0.9306 = {fmt(nf)}", result=nf, unit="PCU/h",
                  source=NF_MODEL.source.cite(), refdata_ids=(NF_MODEL.id, NF_EXPONENT.id), errata=("E2-02",))
        cap = c if policy.nfpc_capacity == "adjusted" else c0
        nfpc = nf / cap
        trace.add(step_id="T8", name="Number of followers as percent of capacity", scope=SCOPE,
                  reference="Sec. 2.11", formula="NFPC = NF / C",
                  inputs=[TraceInput("NF", nf, "PCU/h", "T7"),
                          TraceInput(f"C ({policy.nfpc_capacity})", cap, "PCU/h", "T5" if cap == c else "T4")],
                  substituted=f"{fmt(nf)} / {fmt(cap)} = {fmt(nfpc)}", result=nfpc, unit="-",
                  source=LOS_NFPC.source.cite(), refdata_ids=(LOS_NFPC.id,), settings=(policy.tag("nfpc_capacity"),),
                  errata=("E2-08",))
        los_nfpc = _los(trace, "T9", "LOS by NFPC", LOS_NFPC, nfpc, "NFPC", "T8", policy, True)
        los_vc = _los(trace, "T9b", "v/c range (Table 2.9, for information)", LOS_VC_TWO, vc, "v/c", "T6", policy,
                      False)
        los, measure = los_nfpc, "NFPC (Table 2.9)"
        if inp.aadt_pcu is not None:
            daily = inp.aadt_pcu
            los_daily = _los(trace, "T10", "Service volume check (PCU/day)", LOS_DAILY, daily, "AADT", "user input",
                             policy, False)
            up = registry.get("R2-32").value
            if daily >= up:
                issues.append(Issue("W", "upgrade", f"AADT {fmt(daily)} PCU/day reaches the {fmt(up)} PCU/day "
                                    "threshold for upgrading to four-lane divided (Table 2.9).", SCOPE, "aadt_pcu",
                                    _cite("R2-32")))
    headline = {"LOS": los, "LOS measure": measure, "Two-way flow Q (PCU/h)": q, "Base capacity C0 (PCU/h)": c0,
                "Adjusted capacity C (PCU/h)": c, "v/c": vc, "Followers NF (PCU/h)": nf, "NFPC": nfpc}
    rows = [("Base capacity C0", c0, "PCU/h", basis), ("fw", f["fw"], "-", "Table 2.6"),
            ("fps", f["fps"], "-", "Table 2.7"), ("fds", f["fds"], "-", "Table 2.8"),
            ("Adjusted capacity C", c, "PCU/h", "Sec. 2.10")]
    rows += [("Se", se, "PCU/veh", SE[inp.road_type].equation_id)] if se is not None else []
    rows += [("Flow Q", q, "PCU/h", ""), ("v/c", vc, "-", ""), ("v/c LOS range", los_vc, "", "")]
    if nf is not None:
        rows += [("NF", nf, "PCU/h", "Exec. Summary Eq 5"), ("NFPC", nfpc, "-", ""), ("LOS by NFPC", los_nfpc, "",
                                                                                      "Table 2.9")]
    if daily is not None:
        rows += [("AADT", daily, "PCU/day", ""), ("LOS by daily service volume", los_daily, "", "Table 2.9")]
    table = LOS_VC_SINGLE if inp.road_type == SINGLE else LOS_NFPC
    value = vc if inp.road_type == SINGLE else nfpc
    return FacilityResult(
        chapter=registry.get("R2-01").source.chapter, facility="two_lane", los=los, primary_measure=f"LOS by {measure}",
        primary_value=value, headline=headline,
        tables=[ResultTable("Segment results", ("Measure", "Value", "Unit", "Source"), tuple(rows))],
        trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 2 (Single, Intermediate and Two Lane Interurban Roads) only",
        los_note="LOS from NFPC (Sec. 2.11); the v/c range of Table 2.9 is shown for information." if nf is not None
        else "LOS from v/c (Table 2.10, single lane roads).",
        charts=[ChartSeries("los", f"{'NFPC' if nf is not None else 'v/c'} with {table.source.item} LOS bands",
                            "Segment", "NFPC" if nf is not None else "v/c", (inp.name or "segment",), (value,),
                            table.id, f"Bands: {table.source.cite()}.")],
        values={"se": se, "q": q, "c0": c0, "c": c, "factors": f, "vc": vc, "nf": nf, "nfpc": nfpc,
                "los_nfpc": los_nfpc, "los_vc": los_vc, "los_daily": los_daily, "los": los})
