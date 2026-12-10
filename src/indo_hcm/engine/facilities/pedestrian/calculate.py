"""Chapter 9 engine: pedestrian facilities (steps P1-P8) and Walkability Index (W1-W2)."""

from __future__ import annotations

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.common.result import ChartSeries, FacilityResult, ResultTable
from indo_hcm.engine.facilities.pedestrian.inputs import NONE, PedestrianInput, parse_delays, validate
from indo_hcm.engine.facilities.pedestrian.policy import APPROVED_DEFAULT, Chapter9Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, InputError, Issue, errors
from indo_hcm.refdata import ch09_registry as registry
from indo_hcm.refdata.ch09_pedestrian import (ATTRIBUTES, CROSSWALK, FOB_FLOW, FOB_SPACE, FOB_SPEED, FOOTPATH, QOS,
                                              SHY, STAIR_FLOW, STAIR_SPACE, STAIR_SPEED, WEIGHTS)

SCOPE = "pedestrian"
_LOS_ORDER = ("A", "B", "C", "D", "E", "F")
_FLOW = {"stairway": (STAIR_FLOW, STAIR_SPEED, STAIR_SPACE), "fob": (FOB_FLOW, FOB_SPEED, FOB_SPACE)}
_NAMES = {"footpath": "Footpath", "crosswalk": "Crosswalk", "stairway": "Stairway", "fob": "Foot over bridge"}


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


def shy_distance(obstacle: str, degree: str) -> tuple[float, str]:
    """Table 9.7 shy distance (m) for one obstacle and the printed basis."""
    lo, hi = SHY.value(obstacle, "low"), SHY.value(obstacle, "high")
    if degree == "low":
        return lo, f"{SHY.printed(obstacle, 'low')} (moderate)"
    if degree == "high":
        return hi, f"{SHY.printed(obstacle, 'high')} (high)"
    return (lo + hi) / 2, f"middle of {SHY.printed(obstacle, 'low')}-{SHY.printed(obstacle, 'high')}"


def _lookup(x: float, table, worse_is_later: bool, policy: Chapter9Policy):
    worse = "later" if worse_is_later else "earlier"
    better = "earlier" if worse_is_later else "later"
    return find_band(x, table.bands, worse if policy.los_boundary == "worse" else better)


def _worst(labels) -> str:
    return max(labels, key=_LOS_ORDER.index)


def _band_errata(table, m) -> tuple[str, ...]:
    out = list(table.errata) if m.how != "inside" else []
    if m.band.printed in ("Variable",) or m.band.printed.startswith("-"):
        out += [e for e in table.errata if e not in out]
    return tuple(dict.fromkeys(out))


def _crosswalk(inp, policy, trace):
    d = parse_delays(inp.delays)
    if d:
        avg = sum(d) / len(d)
        trace.add(step_id="C1", name="Average pedestrian delay (field data)", scope=SCOPE,
                  reference="Sec. 9.7.2.2", formula="\\bar d = \\sum d_i / n",
                  inputs=[TraceInput(f"d{i + 1}", x, "s", "field observation") for i, x in enumerate(d)],
                  substituted=f"{fmt(sum(d))} / {len(d)} = {fmt(avg)}", result=avg, unit="s",
                  source=_cite("R9-12"), refdata_ids=("R9-12",), errata=("E9-01",))
    else:
        avg = inp.avg_delay
        trace.add(step_id="C1", name="Average pedestrian delay (field data)", scope=SCOPE, reference="Sec. 9.7.2.2",
                  formula="\\bar d (observed)", inputs=[TraceInput("average delay", avg, "s", "user input")],
                  substituted=f"{fmt(avg)} s", result=avg, unit="s", source=_cite("R9-12"), refdata_ids=("R9-12",),
                  errata=("E9-01",))
    m = _lookup(avg, CROSSWALK, True, policy)
    trace.add(step_id="C2", name="Crosswalk PLOS", scope=SCOPE, reference="Table 9.11", formula="PLOS(d)",
              inputs=[TraceInput("average delay", avg, "s", "C1")],
              substituted=f"{fmt(avg)} s -> band '{m.band.printed}' ({m.how}) -> LOS {m.band.label}",
              result=m.band.label, unit="LOS", source=CROSSWALK.source.cite(), refdata_ids=(CROSSWALK.id,),
              settings=(policy.tag("los_boundary"),), errata=_band_errata(CROSSWALK, m), is_final=True)
    los = m.band.label
    return FacilityResult(
        chapter=registry.get("R9-01").source.chapter, facility="pedestrian", los=los,
        primary_measure="PLOS by average pedestrian delay (Table 9.11)", primary_value=avg,
        headline={"LOS": los, "PLOS": los, "Average delay (s)": avg, "Observations": len(d) if d else "average given"},
        tables=[ResultTable("Observed delays", ("Pedestrian", "Delay (s)"),
                            tuple((f"{i + 1}", x) for i, x in enumerate(d)))] if d else [],
        trace=trace, issues=[], policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 9 (Pedestrian Facilities) only",
        los_note="Crosswalk PLOS from field-observed average delay (Table 9.11); the chapter has no delay model.",
        charts=[], values={"avg_delay": avg, "los": los, "n": len(d)})


def _walkability(inp, policy, trace, step_base):
    col = inp.weight_land_use or inp.land_use
    a = [WEIGHTS.value(attr, col) for attr in ATTRIBUTES]
    b = inp.ratings()
    terms = [x * y for x, y in zip(a, b)]
    wi = sum(terms)
    trace.add(step_id=f"W{step_base}", name="Walkability Index", scope=SCOPE, reference="Eq 9.9, Table 9E.5",
              formula="WI = \\sum_{i=1}^{10} A_i B_i",
              inputs=[TraceInput(f"A{i + 1} x B{i + 1} ({attr})", t, "-",
                                 f"A {WEIGHTS.printed(attr, col)} ({col.lower()}) x B {b[i]}")
                      for i, (attr, t) in enumerate(zip(ATTRIBUTES, terms))],
              substituted=" + ".join(fmt(t) for t in terms) + f" = {fmt(wi)}", result=wi, unit="WI",
              source=WEIGHTS.source.cite(), refdata_ids=("R9-10", WEIGHTS.id, "R9-15a", "R9-15b"),
              errata=("E9-06",) if inp.weight_land_use and inp.weight_land_use != inp.land_use else ())
    m = find_band(wi, QOS.bands, "earlier" if policy.los_boundary == "worse" else "later")
    trace.add(step_id=f"W{step_base + 1}", name="Quality of service", scope=SCOPE, reference="Table 9.14",
              formula="QOS(WI)", inputs=[TraceInput("WI", wi, "-", f"W{step_base}")],
              substituted=f"{fmt(wi)} -> band '{m.band.printed}' -> QOS {m.band.label}", result=m.band.label,
              unit="QOS", source=QOS.source.cite(), refdata_ids=(QOS.id,), is_final=inp.footpath_task == "qos")
    rows = tuple((attr.replace("_", " "), ai, bi, t) for attr, ai, bi, t in zip(ATTRIBUTES, a, b, terms))
    return wi, m.band.label, col, rows


def analyze(inp: PedestrianInput, policy: Chapter9Policy = APPROVED_DEFAULT) -> FacilityResult:
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    if inp.facility_type == "crosswalk":
        res = _crosswalk(inp, policy, trace)
        res.issues = issues
        return res
    ft = inp.facility_type
    headline: dict[str, object] = {}
    tables: list[ResultTable] = []
    charts: list[ChartSeries] = []
    values: dict[str, object] = {}
    los = None
    primary_measure, primary_value = "", None
    los_note = ""
    if inp.needs_flow:
        shy_rows, shy_total = [], 0.0
        for side, ob in (("left edge", inp.edge_left), ("right edge", inp.edge_right)):
            if ob != NONE:
                v, how = shy_distance(ob, policy.shy_degree)
                shy_rows.append(TraceInput(f"{side}: {SHY.row_labels_as_printed[ob]}", v, "m", f"Table 9.7, {how}"))
                shy_total += v
        if inp.extra_shy:
            shy_rows.append(TraceInput("other obstructions", inp.extra_shy, "m", "user input (Table 9.7)"))
            shy_total += inp.extra_shy
        we = inp.width - shy_total
        trace.add(step_id="P1", name="Effective width", scope=SCOPE, reference="Sec. 9.6.1, Table 9.7",
                  formula="W_e = W - \\sum shy", inputs=[TraceInput("W", inp.width, "m", "user input"), *shy_rows],
                  substituted=f"{fmt(inp.width)} - {fmt(shy_total)} = {fmt(we)}", result=we, unit="m",
                  source=SHY.source.cite(), refdata_ids=(SHY.id, "R9-04") + (("R9-14",) if ft != "footpath" else ()),
                  settings=(policy.tag("shy_degree"),), errata=("E9-09",) if ft == "stairway" else ())
        if not we > 0:
            raise CalculationError(Issue("E", "effective_width", f"Effective width {fmt(we)} m is not positive: the shy "
                                         "distances exceed the width (Table 9.7).", SCOPE, "width",
                                         SHY.source.cite()))
        count = inp.peak_count
        if inp.growth_rate and inp.years:
            grown = count * (1 + inp.growth_rate / 100) ** inp.years
            trace.add(step_id="P2", name="Peak count after growth", scope=SCOPE, reference="Example Problem 1",
                      formula="N_n = N (1 + r)^n",
                      inputs=[TraceInput("N", count, "ped", "user input"), TraceInput("r", inp.growth_rate, "%",
                                                                                     "user input"),
                              TraceInput("n", inp.years, "years", "user input")],
                      substituted=f"{fmt(count)} x (1 + {fmt(inp.growth_rate)}/100)^{inp.years} = {fmt(grown)}",
                      result=grown, unit="ped", source=_cite("R9-16"), refdata_ids=("R9-16",),
                      settings=(policy.tag("growth"),), errata=("E9-10",))
            count = grown
        qp = count / (inp.period_min * we)
        trace.add(step_id="P3", name="Peak unit flow rate", scope=SCOPE, reference="Sec. 9.7.2, Example 9.9.1",
                  formula="Q_p = N / (T \\times W_e)",
                  inputs=[TraceInput("N", count, "ped", "P2" if count != inp.peak_count else "user input"),
                          TraceInput("T", inp.period_min, "min", "user input"), TraceInput("We", we, "m", "P1")],
                  substituted=f"{fmt(count)} / ({fmt(inp.period_min)} x {fmt(we)}) = {fmt(qp)}", result=qp,
                  unit="ped/min/m", source=_cite("R9-01"), refdata_ids=("R9-01",))
        flow_table = FOOTPATH[inp.land_use] if ft == "footpath" else _FLOW[ft][0]
        m = _lookup(qp, flow_table, True, policy)
        los_flow = m.band.label
        trace.add(step_id="P4", name="PLOS by flow", scope=SCOPE, reference=flow_table.source.item,
                  formula="PLOS(Q_p)", inputs=[TraceInput("Qp", qp, "ped/min/m", "P3")],
                  substituted=f"{fmt(qp)} -> band '{m.band.printed}' ({m.how}) -> LOS {los_flow}", result=los_flow,
                  unit="LOS", source=flow_table.source.cite(), refdata_ids=(flow_table.id,),
                  settings=(policy.tag("los_boundary"),), errata=_band_errata(flow_table, m),
                  is_final=ft == "footpath" and inp.footpath_task == "plos" or (
                      ft != "footpath" and (inp.speed is None or policy.stair_fob_measure == "flow")))
        los = los_flow
        primary_measure, primary_value = f"PLOS by peak unit flow ({flow_table.source.item})", qp
        headline.update({"PLOS": los, "Unit flow Qp (ped/min/m)": qp, "Effective width We (m)": we,
                         "Peak count used": count})
        values.update({"we": we, "shy_total": shy_total, "count": count, "qp": qp, "los_flow": los_flow})
        charts.append(ChartSeries("flow", "Peak unit flow against the PLOS bands", _NAMES[ft], "ped/min/m",
                                  (_NAMES[ft],), (qp,), flow_table.id, f"{flow_table.name}, bands as printed."))
        los_note = f"PLOS from the peak unit flow on the effective width ({flow_table.source.item})."
        if ft != "footpath" and inp.speed is not None:
            space = inp.speed / qp if qp > 0 else None
            _, speed_t, space_t = _FLOW[ft]
            ms = _lookup(inp.speed, speed_t, False, policy)
            measures = {"flow": los_flow, "speed": ms.band.label}
            subs = f"speed {fmt(inp.speed)} -> '{ms.band.printed}' -> {ms.band.label}"
            ids = [speed_t.id]
            errs = list(_band_errata(speed_t, ms))
            if space is not None:
                mp = _lookup(space, space_t, False, policy)
                measures["space"] = mp.band.label
                subs += f"; space S = Vp/Qp = {fmt(inp.speed)}/{fmt(qp)} = {fmt(space)} -> '{mp.band.printed}' -> " \
                        f"{mp.band.label}"
                ids += [space_t.id, "R9-13"]
                errs += _band_errata(space_t, mp)
            combined = _worst(measures.values()) if policy.stair_fob_measure == "worse_of" else los_flow
            trace.add(step_id="P5", name="PLOS by speed and space", scope=SCOPE, reference=speed_t.source.item,
                      formula="PLOS(V_p), S = V_p / Q_p (Eq 9.2)",
                      inputs=[TraceInput("Vp", inp.speed, "m/min", "user input (field)"),
                              TraceInput("Qp", qp, "ped/min/m", "P3")],
                      substituted=subs + f" -> governing LOS {combined}", result=combined, unit="LOS",
                      source=speed_t.source.cite(), refdata_ids=tuple(ids),
                      settings=(policy.tag("stair_fob_measure"), policy.tag("los_boundary")),
                      errata=tuple(dict.fromkeys(errs + ["E9-09"])), is_final=policy.stair_fob_measure == "worse_of")
            los = combined
            headline.update({"PLOS": los, "PLOS by flow": los_flow, "PLOS by speed": ms.band.label,
                             "Speed (m/min)": inp.speed})
            if space is not None:
                headline.update({"PLOS by space": measures["space"], "Space (m2/ped)": space})
            values.update({"space": space, "measures": measures})
        if ft == "footpath" and inp.footpath_task == "design":
            band = next(b for b in flow_table.bands if b.label == inp.target_los)
            rate = inp.design_rate if inp.design_rate is not None else band.upper
            we_req = count / (inp.period_min * rate)
            total = we_req + shy_total
            widen = max(0.0, total - inp.width)
            trace.add(step_id="P6", name=f"Width for LOS {inp.target_los}", scope=SCOPE,
                      reference="Example Problem 2", formula="W_e = N / (T \\times q_d); W = W_e + \\sum shy",
                      inputs=[TraceInput("N", count, "ped", "P3"), TraceInput("T", inp.period_min, "min", "user input"),
                              TraceInput("design flow qd", rate, "ped/min/m",
                                         "user input" if inp.design_rate is not None else
                                         f"upper limit of LOS {inp.target_los} '{band.printed}'"),
                              TraceInput("shy distances", shy_total, "m", "P1")],
                      substituted=f"We = {fmt(count)} / ({fmt(inp.period_min)} x {fmt(rate)}) = {fmt(we_req)}; "
                                  f"W = {fmt(we_req)} + {fmt(shy_total)} = {fmt(total)}; widening = {fmt(total)} - "
                                  f"{fmt(inp.width)} = {fmt(widen)}", result=total, unit="m",
                      source=_cite("R9-17"), refdata_ids=(flow_table.id, "R9-02", "R9-17"), errata=("E9-08",), is_final=True)
            headline.update({"Target LOS": inp.target_los, "Design flow (ped/min/m)": rate,
                             "Required effective width (m)": we_req, "Required total width (m)": total,
                             "Widening (m)": widen})
            values.update({"design_rate": rate, "we_req": we_req, "total_req": total, "widening": widen})
    if inp.needs_ratings:
        wi, qos, col, rows = _walkability(inp, policy, trace, 1)
        tables.append(ResultTable(f"Walkability Index (Eq 9.9), weights: {col.lower()}",
                                  ("Attribute", "Importance Ai", "Satisfaction Bi", "Ai x Bi"), rows))
        headline.update({"QOS": qos, "Walkability Index": wi})
        values.update({"wi": wi, "qos": qos, "weights": col})
        if los is None:
            los, primary_measure, primary_value = qos, "QOS by Walkability Index (Table 9.14)", wi
            los_note = "Quality of service from the Walkability Index (Eq 9.9, Table 9.14); there is no QOS F."
        else:
            los_note += " QOS from the Walkability Index is reported beside it (Table 9.14)."
    values["los"] = los
    title = _NAMES[ft] + (f", {inp.land_use.lower()}" if ft == "footpath" else "")
    return FacilityResult(
        chapter=registry.get("R9-01").source.chapter, facility="pedestrian", los=los,
        primary_measure=primary_measure, primary_value=primary_value, headline={"LOS": los, "Facility": title, **headline},
        tables=tables, trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 9 (Pedestrian Facilities) only", los_note=los_note, charts=charts,
        values=values)
