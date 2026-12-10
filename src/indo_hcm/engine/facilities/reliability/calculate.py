"""Chapter 10 engine: travel-time reliability measures and LOS from field data (steps T1-T4)."""

from __future__ import annotations

import math

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.common.result import ChartSeries, FacilityResult, ResultTable
from indo_hcm.engine.facilities.reliability.inputs import PRIVATE, ReliabilityInput, parse_periods, validate
from indo_hcm.engine.facilities.reliability.policy import APPROVED_DEFAULT, Chapter10Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, InputError, Issue, errors
from indo_hcm.refdata import ch10_registry as registry
from indo_hcm.refdata.ch10_reliability import MEASURE_NAMES, TABLE_ITEMS, TABLE_MEASURES, TABLES

SCOPE = "reliability"
_ORDER = ("A", "B", "C", "D", "E")
_SPREAD_PT_TABLES = ("bus", "two_wheeler", "car_4lane")


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


def percentile(values: list[float], pct: float, how: str) -> float:
    """Percentile (pct in %) of the samples: linear interpolation at (n - 1)p, or nearest rank."""
    xs = sorted(values)
    p = pct / 100
    if how == "nearest_rank":
        return xs[max(0, math.ceil(p * len(xs)) - 1)]
    pos = (len(xs) - 1) * p
    lo = math.floor(pos)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (pos - lo) * (xs[hi] - xs[lo])


def _pt_is_spread(los_table: str, policy: Chapter10Policy) -> bool:
    if policy.pt_definition == "by_table":
        return los_table in _SPREAD_PT_TABLES
    return policy.pt_definition == "t90_t10"


def measures_for(stats: dict, inp: ReliabilityInput, policy: Chapter10Policy) -> tuple[dict, dict]:
    """Per-km measures in minutes (indices as ratios) and the formula used for each."""
    length, ff = inp.length_km, inp.free_flow
    avg, sd, t10, t90, t95 = (stats.get(k) for k in ("avg", "sd", "t10", "t90", "t95"))
    m, how = {}, {}
    if avg is not None:
        m["avg"], how["avg"] = avg / length, f"{fmt(avg)} / {fmt(length)}"
        if sd is not None:
            m["cv"], how["cv"] = sd / avg, f"SD / mean = {fmt(sd)} / {fmt(avg)} (Eq 10.3, ratio)"
    if t10 is not None and t90 is not None:
        m["spread"], how["spread"] = (t90 - t10) / length, f"({fmt(t90)} - {fmt(t10)}) / {fmt(length)}"
    if _pt_is_spread(inp.los_table, policy):
        if "spread" in m:
            m["pt"], how["pt"] = m["spread"], f"T90 - T10 per km = {how['spread']} (R10-12)"
    elif t95 is not None:
        m["pt"], how["pt"] = t95 / length, f"T95 per km = {fmt(t95)} / {fmt(length)} (Sec. 10.3)"
    if t95 is not None and avg is not None:
        m["bt"], how["bt"] = (t95 - avg) / length, f"(T95 - mean) / L = ({fmt(t95)} - {fmt(avg)}) / {fmt(length)}"
        m["bti"], how["bti"] = (t95 - avg) / avg, f"(T95 - mean) / mean (Eq 10.4) = ({fmt(t95)} - {fmt(avg)}) / " \
                                                  f"{fmt(avg)}"
    if t95 is not None and ff is not None:
        if policy.pti_basis == "eq_10_5":
            m["pti"], how["pti"] = t95 / ff, f"T95 / free-flow time (Eq 10.5) = {fmt(t95)} / {fmt(ff)}"
        else:
            m["pti"], how["pti"] = t95 / length / ff, f"(T95 / L) / free-flow time (Example 10.17.2) = " \
                                                      f"({fmt(t95)} / {fmt(length)}) / {fmt(ff)}"
    return m, how


def _table_value(measure: str, value: float, table) -> float:
    """Convert a per-km minute value or a ratio to the unit printed in the table."""
    if table.unit_of_bands == "s/km":
        return value * registry.get("R10-15").value
    if table.unit_of_bands == "%":
        return value * 100
    return value


def analyze(inp: ReliabilityInput, policy: Chapter10Policy = APPROVED_DEFAULT) -> FacilityResult:
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    corridor = inp.corridor if inp.los_table in PRIVATE else ""
    all_measures = TABLE_MEASURES[inp.los_table]
    selected = ("pt", "pti") if policy.measures == "recommended" and inp.los_table == "private_ttr" else all_measures
    p95, p90, p10 = (registry.get(r).value for r in ("R10-14a", "R10-14b", "R10-14c"))
    if inp.data_mode == "samples":
        periods = []
        for label, vals in parse_periods(inp.samples):
            n = len(vals)
            avg = sum(vals) / n
            dof = n - 1 if policy.sd == "sample" else n
            sd = math.sqrt(sum((v - avg) ** 2 for v in vals) / dof)
            st = {"avg": avg, "sd": sd, "t10": percentile(vals, p10, policy.percentile),
                  "t90": percentile(vals, p90, policy.percentile), "t95": percentile(vals, p95, policy.percentile)}
            trace.add(step_id="T1", name=f"Travel-time statistics, {label}", scope=label,
                      reference="Sec. 10.3, Example 10.17.2", formula="mean, SD, T10, T90, T95 of the samples",
                      inputs=[TraceInput(f"t{i + 1}", v, "min", "field observation") for i, v in enumerate(vals)],
                      substituted=f"n {n}; mean {fmt(avg)}; SD {fmt(sd)}; T10 {fmt(st['t10'])}; T90 {fmt(st['t90'])}; "
                                  f"T95 {fmt(st['t95'])} (segment, min)", result=avg, unit="min",
                      source=_cite("R10-03"), refdata_ids=("R10-03", "R10-14a", "R10-14b", "R10-14c"),
                      settings=(policy.tag("sd"), policy.tag("percentile")), errata=("E10-09",))
            periods.append((label, st, n))
    else:
        st = {k: getattr(inp, k) for k in ("avg", "sd", "t10", "t90", "t95")}
        trace.add(step_id="T1", name="Travel-time statistics (given)", scope="Summary", reference="Sec. 10.3",
                  formula="measured statistics", inputs=[TraceInput(k, v, "min", "user input (field)")
                                                         for k, v in st.items() if v is not None],
                  substituted="; ".join(f"{k} {fmt(v)}" for k, v in st.items() if v is not None), result=st["avg"],
                  unit="min", source=_cite("R10-03"), refdata_ids=("R10-03",))
        periods = [("Summary", st, None)]
    rows, period_los, missing_any = [], {}, set()
    chart_vals = []
    for label, st, n in periods:
        m, how = measures_for(st, inp, policy)
        trace.add(step_id="T2", name=f"Reliability measures, {label}", scope=label,
                  reference="Eq 10.3-10.5, Example 10.17.2", formula="per-km measures",
                  inputs=[TraceInput("L", inp.length_km, "km", "user input")] +
                         ([TraceInput("free-flow time", inp.free_flow, "min", "user input")] if inp.free_flow else []),
                  substituted="; ".join(f"{MEASURE_NAMES[k]} = {how[k]} = {fmt(v)}" for k, v in m.items()),
                  result=m.get("pt", m.get("avg")), unit="min/km",
                  source=f"{_cite('R10-02')}; {_cite('R10-04')}",
                  refdata_ids=("R10-02", "R10-03", "R10-04", "R10-12"),
                  settings=(policy.tag("pt_definition"), policy.tag("pti_basis")),
                  errata=("E10-01", "E10-02", "E10-03"))
        los_by, parts, ids, errs = {}, [], [], []
        for k in all_measures:
            if k not in m:
                if k in selected:
                    missing_any.add(k)
                continue
            table = TABLES[(inp.los_table, corridor, k)]
            x = _table_value(k, m[k], table)
            worse = policy.los_boundary == "worse"
            match = find_band(x, table.bands, "later" if worse else "earlier")
            los_by[k] = match.band.label
            unit = "" if table.unit_of_bands == "-" else f" {table.unit_of_bands}"
            parts.append(f"{MEASURE_NAMES[k]} {fmt(x)}{unit} -> '{match.band.printed}' "
                         f"({match.how}) -> {match.band.label}" + ("" if k in selected else " (information)"))
            ids.append(table.id)
            if match.how != "inside":
                errs += table.errata
        governing = [los_by[k] for k in selected if k in los_by]
        if not governing:
            raise CalculationError(Issue("E", "measures_missing", f"{label}: none of the measures that set the LOS "
                                         f"({', '.join(MEASURE_NAMES[k] for k in selected)}) can be computed from the "
                                         "data given (free-flow time needed for PTI; T95 or T10/T90 for PT).",
                                         SCOPE, "free_flow"))
        los = max(governing, key=_ORDER.index)
        period_los[label] = los
        trace.add(step_id="T3", name=f"LOS, {label}", scope=label, reference=TABLE_ITEMS[inp.los_table],
                  formula="LOS = worse of the governing measures",
                  inputs=[TraceInput(MEASURE_NAMES[k], m[k], "", "T2") for k in los_by],
                  substituted="; ".join(parts) + f" -> LOS {los}", result=los, unit="LOS",
                  source=TABLES[(inp.los_table, corridor, all_measures[0])].source.cite(),
                  refdata_ids=tuple(ids) + (("R10-13",) if inp.los_table == "private_ttr" else ()),
                  settings=(policy.tag("measures"), policy.tag("los_boundary")),
                  errata=tuple(dict.fromkeys(errs + ["E10-10"])), is_final=len(periods) == 1)
        rows.append((label, n if n is not None else "-", *(m.get(k) for k in all_measures),
                     *(los_by.get(k, "-") for k in all_measures), los))
        chart_vals.append(m.get(selected[0]))
    overall = max(period_los.values(), key=_ORDER.index)
    worst = [p for p, v in period_los.items() if v == overall]
    if len(periods) > 1:
        trace.add(step_id="T4", name="Worst period", scope=SCOPE, reference=TABLE_ITEMS[inp.los_table],
                  formula="LOS = worst period LOS", inputs=[TraceInput(p, None, "", v) for p, v in period_los.items()],
                  substituted="; ".join(f"{p}: {v}" for p, v in period_los.items()) + f" -> {overall}",
                  result=overall, unit="LOS", source=_cite("R10-01"), refdata_ids=("R10-01",), is_final=True)
    for k in sorted(missing_any):
        issues.append(Issue("W", "measure_missing", f"{MEASURE_NAMES[k]} could not be computed from the data given; "
                            "the LOS uses the other measures.", SCOPE, "free_flow" if k == "pti" else "t95"))
    units = {k: ("ratio" if k in ("pti", "bti", "cv") else "min/km") for k in all_measures}
    first = TABLES[(inp.los_table, corridor, selected[0])]
    headline = {"LOS": overall, "LOS table": TABLE_ITEMS[inp.los_table] + (f", {corridor.lower()}" if corridor else ""),
                "Periods": len(periods), "Worst period(s)": ", ".join(worst),
                "Measures setting the LOS": ", ".join(MEASURE_NAMES[k] for k in selected)}
    if len(periods) == 1:
        m1 = measures_for(periods[0][1], inp, policy)[0]
        headline.update({f"{MEASURE_NAMES[k]} ({units[k]})": v for k, v in m1.items() if k in all_measures})
    return FacilityResult(
        chapter=registry.get("R10-01").source.chapter, facility="reliability", los=overall,
        primary_measure=f"Travel-time reliability LOS ({TABLE_ITEMS[inp.los_table]})",
        primary_value=chart_vals[0] if len(periods) == 1 else None, headline=headline,
        tables=[ResultTable("Reliability measures by period (per km; indices as ratios)",
                            ("Period", "Samples", *(f"{MEASURE_NAMES[k]} ({units[k]})" for k in all_measures),
                             *(f"LOS {k.upper()}" for k in all_measures), "LOS"), tuple(rows))],
        trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 10 (Travel Time Reliability) only",
        los_note="LOS A-E from field travel-time data (the chapter defines no LOS F and no predictive model).",
        charts=[ChartSeries("periods", f"{MEASURE_NAMES[selected[0]]} by period", "Period",
                            "min/km" if units[selected[0]] == "min/km" else "-",
                            tuple(p for p, _, _ in periods), tuple(v if v is not None else 0 for v in chart_vals), "",
                            "Bands are printed in the table's own unit (sec/km for Tables 10.1-10.2).")],
        values={"periods": {p: measures_for(s, inp, policy)[0] for p, s, _ in periods}, "period_los": period_los,
                "los": overall, "stats": {p: s for p, s, _ in periods}, "first_table": first.id})
