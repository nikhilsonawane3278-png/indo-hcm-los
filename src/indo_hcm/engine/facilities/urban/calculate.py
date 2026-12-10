"""Chapter 5 engine: urban road mid-block segments (steps U1-U12)."""

from __future__ import annotations

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.common.result import ChartSeries, FacilityResult, ResultTable
from indo_hcm.engine.facilities.urban.inputs import UrbanRoadInput, validate
from indo_hcm.engine.facilities.urban.policy import APPROVED_DEFAULT, Chapter5Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, InputError, Issue, errors
from indo_hcm.refdata import ch05_registry as registry
from indo_hcm.refdata.ch05_urban_roads import (CAPACITY, DIVIDED_TYPES, DSV, FACTORS, LANE_CAPACITY,
                                               LANES_PER_DIRECTION, LOS_FFS, LOS_VC, PCU_T52, PCU_T53, SE, SE_GROUPS,
                                               TWO)

SCOPE = "segment"


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


def _group(road_type: str) -> str:
    return "undivided" if road_type == TWO else "divided"


def _label(road_type: str) -> str:
    return road_type.replace("_", " ").lower()


# --------------------------------------------------------------------------- flow
def pcu_values(inp: UrbanRoadInput, policy: Chapter5Policy, road_type: str, issues: list[Issue]) -> dict:
    group = _group(road_type)
    use_52 = inp.analysis == "design" or policy.pcu_table == "table_5_2"
    primary = PCU_T52[group] if use_52 else PCU_T53[road_type]
    fallback = PCU_T52[group]
    out = {}
    for cls, n in inp.volumes.items():
        if not n:
            continue
        if cls in inp.site_pcu:
            out[cls] = (inp.site_pcu[cls], "site PCU (user input)", ())
            continue
        rv = primary.get(cls)
        if rv is not None:
            out[cls] = (rv.value, f"{primary.source.item} median, {primary.variant} ({primary.id})", ())
            continue
        rv = fallback.get(cls) if policy.missing_pcu == "table_5_2" else None
        if rv is None:
            raise CalculationError(Issue("E", "pcu_missing", f"{cls}: no median PCU in {primary.source.item} "
                                         f"({primary.variant})" + ("" if policy.missing_pcu == "error" else
                                                                   " or Table 5.2") +
                                         "; enter a site PCU (E5-07).", SCOPE, "site_pcu", primary.source.cite(),
                                         ("E5-07",)))
        out[cls] = (rv.value, f"Table 5.2 {group} median ({fallback.id}): none in {primary.source.item} (S5-3)",
                    ("E5-06", "E5-07") if cls == "CYR" and road_type == TWO else ("E5-07",))
        issues.append(Issue("W", "pcu_fallback", f"{cls}: no PCU in {primary.source.item} for this road; Table 5.2 "
                            f"{group} median {fmt(rv.value)} used (S5-3).", SCOPE, "volumes", fallback.source.cite(),
                            out[cls][2]))
    return out


def flow_by_pcu(trace, inp, policy, road_type, issues) -> float:
    e = pcu_values(inp, policy, road_type, issues)
    vols = {k: v for k, v in inp.volumes.items() if v}
    q = sum(n * e[c][0] for c, n in vols.items())
    ids = sorted({PCU_T52[_group(road_type)].id} | ({PCU_T53[road_type].id} if inp.analysis == "operational" and
                                                    policy.pcu_table == "by_analysis" else set()))
    trace.add(step_id="U3", name="Flow in PCU (median PCU values)", scope=SCOPE, reference="Table 5.2 / Table 5.3",
              formula="Q = \\sum_i N_i \\times PCU_i",
              inputs=[TraceInput(f"{c}: {fmt(n)} veh/h x PCU", e[c][0], "PCU", e[c][1]) for c, n in vols.items()],
              substituted=" + ".join(f"{fmt(n)} x {fmt(e[c][0])}" for c, n in vols.items()) + f" = {fmt(q)}",
              result=q, unit="PCU/h", source=_cite(ids[-1]), refdata_ids=(*ids, "R5-25"),
              settings=(policy.tag("flow_method"), policy.tag("pcu_table"), policy.tag("missing_pcu")),
              errata=tuple(sorted({x for v in e.values() for x in v[2]})))
    return q


def flow_by_se(trace, inp, policy, road_type) -> tuple[float, float]:
    model = SE[_group(road_type)]
    vols = {k: v for k, v in inp.volumes.items() if v}
    n = sum(vols.values())
    shares = {g: sum(vols.get(c, 0) for c in members) / n for g, members in SE_GROUPS.items()}
    se = model.constant
    parts = [model.constant_printed]
    for t in model.terms:
        x = 1 / n if t.variable == "1/N" else shares[t.variable[2:]]
        se += t.coefficient * x
        parts.append(f"{t.coefficient_printed} x {fmt(x)}")
    trace.add(step_id="U2", name="Stream equivalency factor", scope=SCOPE, reference=model.equation_id,
              formula=model.printed, inputs=[TraceInput("N", n, "veh/h", "user input"),
                                             *(TraceInput(f"P{g}", s, "-", " + ".join(SE_GROUPS[g]) + " / N")
                                               for g, s in shares.items())],
              substituted=" + ".join(parts) + f" = {fmt(se)}", result=se, unit="PCU/veh", source=model.source.cite(),
              refdata_ids=(model.id, "R5-07"), settings=(policy.tag("flow_method"),), errata=("E5-01",),
              notes=("Proportions as fractions (E5-01). Cars carry no term.",))
    q = se * n
    trace.add(step_id="U3", name="Flow in PCU (Se)", scope=SCOPE, reference="Eq 5.1", formula="Q = S_e \\times N",
              inputs=[TraceInput("Se", se, "PCU/veh", "U2"), TraceInput("N", n, "veh/h", "user input")],
              substituted=f"{fmt(se)} x {fmt(n)} = {fmt(q)}", result=q, unit="PCU/h", source=model.source.cite(),
              refdata_ids=(model.id,), settings=(policy.tag("flow_method"),))
    return se, q


def flow(trace, inp, policy, road_type, issues) -> tuple[float | None, float]:
    if inp.flow_input == "pcu":
        trace.add(step_id="U3", name="Flow in PCU (given)", scope=SCOPE, reference="Sec. 5.4.2", formula="Q",
                  inputs=[TraceInput("Q", inp.flow_pcu, "PCU/h", "user input")], substituted=fmt(inp.flow_pcu),
                  result=inp.flow_pcu, unit="PCU/h", source=_cite("R5-25"), refdata_ids=("R5-25",))
        return None, inp.flow_pcu
    if policy.flow_method == "se":
        return flow_by_se(trace, inp, policy, road_type)
    return None, flow_by_pcu(trace, inp, policy, road_type, issues)


# --------------------------------------------------------------------------- capacity
def base_capacity(trace, inp) -> tuple[float, str]:
    if inp.capacity_basis == "operating_speed":
        m = registry.get("R5-12")
        lane = m.constant + m.coefficient("V_op") * inp.operating_speed
        lanes = LANES_PER_DIRECTION[inp.road_type]
        c0 = lane * lanes
        trace.add(step_id="U4", name="Base capacity from operating speed", scope=SCOPE, reference="Eq 5.4",
                  formula="C_0 = (20.11 V_{op} + 210.8) \\times lanes",
                  inputs=[TraceInput("V operating", inp.operating_speed, "km/h", "user input"),
                          TraceInput("lanes per direction", lanes, "-", "road type")],
                  substituted=f"({m.terms[0].coefficient_printed} x {fmt(inp.operating_speed)} + {m.constant_printed}) "
                              f"= {fmt(lane)} x {lanes} = {fmt(c0)}", result=c0, unit="PCU/h/direction",
                  source=m.source.cite(), refdata_ids=(m.id, "R5-13a", "R5-13b"), errata=("E5-04",))
        return c0, "Eq 5.4"
    c = CAPACITY[inp.road_type]
    trace.add(step_id="U4", name="Base capacity", scope=SCOPE, reference="Table 5.4", formula="C_0",
              inputs=[TraceInput("road type", _label(inp.road_type), "-", "user input")],
              substituted=f"{_label(inp.road_type)}: {c.printed} {c.unit}", result=c.value, unit=c.unit,
              source=c.source.cite(), refdata_ids=(c.id,) + (("R5-11",) if inp.road_type in DIVIDED_TYPES[2:] else ()))
    return c.value, "Table 5.4"


def _factor(key: str, x: float, policy) -> tuple[float, str, str]:
    t = FACTORS[key]
    m = find_band(x, t.bands, "later" if policy.los_boundary == "worse" else "earlier")
    return t.value(m.band.label, "factor"), m.band.label, t.id


def adjustment(trace, inp, policy, c0) -> tuple[float, dict[str, float]]:
    f = {"FOP": (1.0, "none", None), "FBS": (1.0, "none", None), "FAC": (1.0, "none", None)}
    if inp.parking == "long_term":
        f["FOP"] = _factor("parking_length", inp.parking_value, policy)
    elif inp.parking == "short_term":
        f["FOP"] = _factor("parking_manoeuvres", inp.parking_value, policy)
    if inp.bus_stop != "none":
        f["FBS"] = _factor(inp.bus_stop, inp.buses_per_hour, policy)
    if inp.access_movements is not None:
        f["FAC"] = _factor("access", inp.access_movements, policy)
    c = c0 * f["FOP"][0] * f["FBS"][0] * f["FAC"][0]
    ids = tuple(v[2] for v in f.values() if v[2])
    trace.add(step_id="U5", name="Capacity with side friction", scope=SCOPE, reference="Eq 5.5",
              formula="C = C_0 \\times F_{OP} \\times F_{BS} \\times F_{AC}",
              inputs=[TraceInput("C0", c0, "PCU/h", "U4"),
                      TraceInput(f"FOP ({inp.parking}, {f['FOP'][1]})", f["FOP"][0], "-",
                                 _cite(f["FOP"][2]) if f["FOP"][2] else "no on-street parking"),
                      TraceInput(f"FBS ({inp.bus_stop}, {f['FBS'][1]})", f["FBS"][0], "-",
                                 _cite(f["FBS"][2]) if f["FBS"][2] else "no bus stop"),
                      TraceInput(f"FAC ({f['FAC'][1]})", f["FAC"][0], "-",
                                 _cite(f["FAC"][2]) if f["FAC"][2] else "no access point")],
              substituted=f"{fmt(c0)} x {fmt(f['FOP'][0])} x {fmt(f['FBS'][0])} x {fmt(f['FAC'][0])} = {fmt(c)}",
              result=c, unit="PCU/h", source=_cite("R5-18"), refdata_ids=("R5-18", *ids) +
              (("R5-24",) if inp.parking != "none" else ()), errata=("E5-05",) if inp.parking != "none" else (),
              notes=("A factor of 1 means the friction type is absent (base section, Sec. 5.3).",), is_final=True)
    return c, {k: v[0] for k, v in f.items()}


# --------------------------------------------------------------------------- LOS
def _los(trace, step_id, name, table, x, measure, origin, prefer_worse, final, policy):
    m = find_band(x, table.bands, prefer_worse if policy.los_boundary == "worse" else
                  ("earlier" if prefer_worse == "later" else "later"))
    trace.add(step_id=step_id, name=name, scope=SCOPE, reference=table.source.item, formula=f"LOS({measure})",
              inputs=[TraceInput(measure, x, table.unit_of_bands, origin)],
              substituted=f"{fmt(x)} -> band '{m.band.printed}' ({m.how}) -> LOS {m.band.label}", result=m.band.label,
              unit="LOS", source=table.source.cite(), refdata_ids=(table.id,),
              settings=(policy.tag("los_boundary"), policy.tag("los_measure")),
              errata=("E5-03",) if m.how != "inside" else (), is_final=final)
    return m.band.label


# --------------------------------------------------------------------------- design
def design(inp, policy, trace, issues) -> FacilityResult:
    _, q = flow(trace, inp, policy, DIVIDED_TYPES[0], issues)
    growth = (1 + inp.growth_rate / 100) ** inp.years
    v = q * growth
    trace.add(step_id="U11", name="Projected design flow", scope=SCOPE, reference="Example 5.5.3",
              formula="V = Q (1 + r/100)^n", inputs=[TraceInput("Q", q, "PCU/h/direction", "U3"),
                                                     TraceInput("r", inp.growth_rate, "%/year", "user input"),
                                                     TraceInput("n", inp.years, "years", "user input")],
              substituted=f"{fmt(q)} x (1 + {fmt(inp.growth_rate)}/100)^{inp.years} = {fmt(v)}", result=v,
              unit="PCU/h/direction", source=_cite("R5-26"), refdata_ids=("R5-26",))
    rows = []
    chosen = None
    for t in DIVIDED_TYPES:
        d = DSV[t]
        ok = v <= d.value
        rows.append((_label(t), CAPACITY[t].value, d.value, "yes" if ok else "no"))
        if ok and chosen is None:
            chosen = t
    trace.add(step_id="U12", name="Road type for LOS C (design service volume)", scope=SCOPE, reference="Table 5.4",
              formula="smallest divided road with DSV >= V",
              inputs=[TraceInput("V", v, "PCU/h/direction", "U11")] +
                     [TraceInput(f"DSV {_label(t)}", DSV[t].value, "PCU/h/direction", DSV[t].id) for t in DIVIDED_TYPES],
              substituted="; ".join(f"{name}: {fmt(d)} ({ok})" for name, _, d, ok in rows) +
                          f" -> {_label(chosen) if chosen else 'none sufficient'}",
              result=_label(chosen) if chosen else "exceeds ten-lane DSV", unit="-", source=_cite(DSV[DIVIDED_TYPES[0]].id),
              refdata_ids=tuple(DSV[t].id for t in DIVIDED_TYPES), errata=("E5-02",),
              notes=("Flow is one direction, so the divided roads (DSV per direction) are compared; the two-lane "
                     "undivided DSV (1680 PCU/h) is for both directions.",), is_final=True)
    if chosen is None:
        issues.append(Issue("W", "beyond_ten_lane", "Projected flow exceeds the ten-lane DSV in Table 5.4.", SCOPE,
                            "volumes", _cite(DSV[DIVIDED_TYPES[-1]].id)))
    return FacilityResult(
        chapter=registry.get("R5-01").source.chapter, facility="urban", los="C" if chosen else "F",
        primary_measure="Road type for LOS C", primary_value=_label(chosen) if chosen else "beyond ten-lane",
        headline={"Road type required (LOS C)": _label(chosen) if chosen else "beyond ten-lane divided",
                  "Present flow Q (PCU/h/direction)": q, "Projected flow V (PCU/h/direction)": v,
                  "Growth factor": growth},
        tables=[ResultTable("Design service volumes (Table 5.4)", ("Road type", "Capacity (PCU/h/direction)",
                                                                   "DSV LOS C (PCU/h/direction)", "Carries V"),
                            tuple(rows))],
        trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 5 (Urban Roads) only",
        los_note="Design for LOS C with the Table 5.4 design service volumes.",
        charts=[ChartSeries("dsv", "Design service volume by road type", "Road type", "PCU/h/direction",
                            tuple(r[0] for r in rows), tuple(r[2] for r in rows), "",
                            "DSV (LOS C) of each divided road against the projected flow.",
                            tuple(v for _ in rows), "Projected flow V", "DSV (LOS C)")],
        values={"q": q, "v": v, "road_type": chosen, "growth": growth})


# --------------------------------------------------------------------------- operational
def analyze(inp: UrbanRoadInput, policy: Chapter5Policy = APPROVED_DEFAULT) -> FacilityResult:
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    trace.add(step_id="U1", name="Road type and analysis", scope=SCOPE, reference="Sec. 5.1.2", formula="-",
              inputs=[TraceInput("road type", _label(inp.road_type), "-", "user input"),
                      TraceInput("analysis", inp.analysis, "-", "user input")],
              substituted=f"{len([i for i in issues if i.severity == 'W'])} warning(s)",
              result=_label(inp.road_type) if inp.analysis == "operational" else "design", unit="-",
              source=_cite("R5-01"), refdata_ids=("R5-01", "R5-02"))
    if inp.analysis == "design":
        return design(inp, policy, trace, issues)
    unit = "PCU/h" if inp.road_type == TWO else "PCU/h/direction"
    se, q = flow(trace, inp, policy, inp.road_type, issues)
    c0, basis = base_capacity(trace, inp)
    c, factors = adjustment(trace, inp, policy, c0)
    vc = q / c
    group = _group(inp.road_type)
    trace.add(step_id="U6", name="Volume to capacity ratio", scope=SCOPE, reference="Sec. 5.4.6", formula="v/c = Q / C",
              inputs=[TraceInput("Q", q, unit, "U3"), TraceInput("C", c, unit, "U5")],
              substituted=f"{fmt(q)} / {fmt(c)} = {fmt(vc)}", result=vc, unit="-", source=LOS_VC[group].source.cite(),
              refdata_ids=(LOS_VC[group].id,))
    pffs = None
    if inp.stream_speed is not None and inp.ffs is not None:
        pffs = inp.stream_speed / inp.ffs * 100
        trace.add(step_id="U8", name="Percentage of free-flow speed", scope=SCOPE, reference=LOS_FFS[group].source.item,
                  formula="\\%FFS = V_s / FFS \\times 100",
                  inputs=[TraceInput("stream speed", inp.stream_speed, "km/h", "user input"),
                          TraceInput("FFS", inp.ffs, "km/h", "user input")],
                  substituted=f"{fmt(inp.stream_speed)} / {fmt(inp.ffs)} x 100 = {fmt(pffs)}", result=pffs, unit="%",
                  source=LOS_FFS[group].source.cite(), refdata_ids=(LOS_FFS[group].id,))
    measure = policy.los_measure if pffs is not None else "vc"
    if policy.los_measure != "vc" and pffs is None:
        issues.append(Issue("W", "ffs_missing", "No stream speed/FFS: LOS from v/c (S5-5).", SCOPE, "ffs"))
    los_vc = _los(trace, "U7", "LOS by v/c", LOS_VC[group], vc, "v/c", "U6", "later", measure == "vc", policy)
    los_ffs = _los(trace, "U9", "LOS by % of free-flow speed", LOS_FFS[group], pffs, "% of FFS", "U8", "earlier",
                   measure == "ffs", policy) if pffs is not None else None
    order = "ABCDEF"
    los = {"vc": los_vc, "ffs": los_ffs, "worse_of": max(los_vc, los_ffs or los_vc, key=order.index)}[measure]
    if measure == "worse_of":
        trace.add(step_id="U10", name="LOS (worse of v/c and % FFS)", scope=SCOPE, reference=LOS_VC[group].source.item,
                  formula="worse(LOS_{v/c}, LOS_{FFS})", inputs=[TraceInput("LOS v/c", los_vc, "LOS", "U7"),
                                                                TraceInput("LOS FFS", los_ffs, "LOS", "U9")],
                  substituted=f"worse({los_vc}, {los_ffs}) = {los}", result=los, unit="LOS",
                  source=LOS_VC[group].source.cite(), refdata_ids=(LOS_VC[group].id, LOS_FFS[group].id),
                  settings=(policy.tag("los_measure"),), errata=("E5-13",), is_final=True)
    d = DSV[inp.road_type]
    share = d.value / CAPACITY[inp.road_type].value
    dsv = share * c
    trace.add(step_id="U12", name="Design service volume (LOS C) and spare flow", scope=SCOPE, reference="Table 5.4",
              formula="DSV = (DSV_{T5.4} / C_{T5.4}) \\times C; spare = DSV - Q",
              inputs=[TraceInput("DSV/C in Table 5.4", share, "-", f"{d.printed} / {CAPACITY[inp.road_type].printed}"),
                      TraceInput("C", c, unit, "U5"), TraceInput("Q", q, unit, "U3")],
              substituted=f"{fmt(share)} x {fmt(c)} = {fmt(dsv)}; {fmt(dsv)} - {fmt(q)} = {fmt(dsv - q)}",
              result=dsv - q, unit=unit, source=d.source.cite(), refdata_ids=(d.id, CAPACITY[inp.road_type].id),
              errata=("E5-02",), notes=("Positive: additional flow that can be carried at LOS C (Example 5.5.4).",))
    headline = {"LOS": los, "LOS measure": {"vc": "v/c", "ffs": "% of FFS", "worse_of": "worse of v/c and % FFS"}
                [measure], f"Flow Q ({unit})": q, f"Capacity C ({unit})": c, "v/c": vc, "% of FFS": pffs,
                f"Spare flow to LOS C DSV ({unit})": dsv - q}
    rows = [("Base capacity C0", c0, unit, basis), ("FOP x FBS x FAC", factors["FOP"] * factors["FBS"] * factors["FAC"],
                                                    "-", "Eq 5.5"), ("Capacity C", c, unit, "Eq 5.5")]
    rows += [("Se", se, "PCU/veh", "Eq 5.2/5.3")] if se is not None else []
    rows += [("Flow Q", q, unit, ""), ("v/c", vc, "-", ""), ("LOS by v/c", los_vc, "", LOS_VC[group].source.item)]
    rows += [("% of FFS", pffs, "%", ""), ("LOS by % FFS", los_ffs, "", LOS_FFS[group].source.item)] \
        if pffs is not None else []
    rows += [("DSV (LOS C)", dsv, unit, "Table 5.4"), ("Spare flow to DSV", dsv - q, unit, "")]
    return FacilityResult(
        chapter=registry.get("R5-01").source.chapter, facility="urban", los=los,
        primary_measure=f"LOS by {headline['LOS measure']} ({LOS_VC[group].source.item})",
        primary_value=vc if measure == "vc" else pffs, headline=headline,
        tables=[ResultTable("Segment results", ("Measure", "Value", "Unit", "Source"), tuple(rows)),
                ResultTable("Service flow at the upper v/c of each LOS", ("LOS", f"Flow ({unit})"),
                            tuple((b.label, b.upper * c) for b in LOS_VC[group].bands if b.upper is not None))],
        trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 5 (Urban Roads) only",
        los_note="LOS from v/c (Tables 5.6/5.7), as the worked examples." if measure == "vc" else
                 "LOS from the measure chosen in S5-5; both are shown.",
        charts=[ChartSeries("vc", f"v/c with {LOS_VC[group].source.item} LOS bands", "Segment", "v/c",
                            (inp.name or "segment",), (vc,), LOS_VC[group].id, f"Bands: {LOS_VC[group].source.cite()}.")],
        values={"se": se, "q": q, "c0": c0, "c": c, "factors": factors, "vc": vc, "pffs": pffs, "los_vc": los_vc,
                "los_ffs": los_ffs, "los": los, "dsv": dsv, "spare": dsv - q})
