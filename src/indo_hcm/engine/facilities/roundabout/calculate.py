"""Chapter 7 engine: four-arm multilane roundabouts (steps R1-R8)."""

from __future__ import annotations

import math

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.common.result import ChartSeries, FacilityResult, ResultTable
from indo_hcm.engine.facilities.roundabout.inputs import RoundaboutInput, validate
from indo_hcm.engine.facilities.roundabout.policy import APPROVED_DEFAULT, Chapter7Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import InputError, Issue, errors
from indo_hcm.refdata import ch07_registry as registry
from indo_hcm.refdata.ch07_roundabouts import ARMS, DIAMETER, GAPS_T75, LOS, MODEL_T76, PCU

SCOPE = "roundabout"


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


def diameter_band(d: float) -> str:
    return find_band(d, DIAMETER.bands, "earlier").band.label


def model_parameters(inp: RoundaboutInput, policy: Chapter7Policy, band: str) -> tuple[float, float, str, tuple]:
    """(A, B, how, refdata ids) of Eq 7.1."""
    sph, half = registry.get("R7-08a").value, registry.get("R7-08b").value
    if inp.critical_gap is not None:
        tc = inp.critical_gap
        tf = registry.get("R7-07a").value * tc
        how = f"field Tc {fmt(tc)} s, Tf = 0.75 Tc = {fmt(tf)} s"
        ids = ("R7-07", "R7-07a", "R7-08")
    elif policy.capacity_model == "table_7_6":
        return (MODEL_T76.value(band, "A"), MODEL_T76.value(band, "B"),
                f"Table 7.6 ({band} m): A {MODEL_T76.printed(band, 'A')}, B {MODEL_T76.printed(band, 'B')}",
                (MODEL_T76.id,))
    else:
        t = MODEL_T76 if policy.capacity_model == "eq_from_table_7_6" else GAPS_T75
        tc, tf = t.value(band, "Tc"), t.value(band, "Tf")
        how = f"{t.source.item} ({band} m): Tc {fmt(tc)} s, Tf {fmt(tf)} s"
        ids = (t.id, "R7-08")
    a = sph / tf
    b = (tc - half * tf) / sph
    return a, b, f"{how}; A = 3600/Tf = {fmt(a)}, B = (Tc - 0.5 Tf)/3600 = {fmt(b)}", ids


def pcu_flow(d: dict[str, float], band: str) -> float:
    return sum(v * PCU.value(band, c) for c, v in d.items() if v)


def analyze(inp: RoundaboutInput, policy: Chapter7Policy = APPROVED_DEFAULT) -> FacilityResult:
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    band = diameter_band(inp.diameter)
    trace.add(step_id="R1", name="Diameter range", scope=SCOPE, reference="Table 7.4-7.6", formula="20 < D ≤ 70",
              inputs=[TraceInput("D", inp.diameter, "m", "user input")], substituted=f"{fmt(inp.diameter)} m -> {band} m",
              result=band, unit="m", source=DIAMETER.source.cite(), refdata_ids=("R7-01", DIAMETER.id, "R7-02a",
                                                                                 "R7-02b"))
    qe, qc = {}, {}
    if inp.flow_input == "pcu":
        for arm in ARMS:
            qe[arm], qc[arm] = inp.qe(arm), inp.qc(arm)
        veh = inp.approach_veh
        trace.add(step_id="R2", name="Entry and circulating flows (given in PCU/h)", scope=SCOPE,
                  reference="Table 7.2", formula="Qe_i, Qc_i",
                  inputs=[TraceInput(f"Qe{a}", qe[a], "PCU/h", "user input") for a in ARMS] +
                         [TraceInput(f"Qc{a}", qc[a], "PCU/h", "user input") for a in ARMS],
                  substituted="; ".join(f"arm {a}: Qe {fmt(qe[a])}, Qc {fmt(qc[a])}" for a in ARMS), result=sum(
                      qe.values()), unit="PCU/h", source=PCU.source.cite(), refdata_ids=(PCU.id,))
    else:
        for arm in ARMS:
            qe[arm], qc[arm] = pcu_flow(inp.entry(arm), band), pcu_flow(inp.circ(arm), band)
            trace.add(step_id="R2", name=f"Flows in PCU, arm {arm}", scope=f"arm {arm}", reference="Table 7.4",
                      formula="Q = \\sum_i N_i \\times PCU_i(D)",
                      inputs=[TraceInput(f"entry {c}", v, "veh/h", f"PCU {PCU.printed(band, c)}")
                              for c, v in inp.entry(arm).items() if v] +
                             [TraceInput(f"circulating {c}", v, "veh/h", f"PCU {PCU.printed(band, c)}")
                              for c, v in inp.circ(arm).items() if v],
                      substituted=f"Qe{arm} = {fmt(qe[arm])}; Qc{arm} = {fmt(qc[arm])}", result=qe[arm],
                      unit="PCU/h", source=PCU.source.cite(), refdata_ids=(PCU.id,))
        veh = sum(v for arm in ARMS for v in inp.entry(arm).values() if v)
    a, b, how, ids = model_parameters(inp, policy, band)
    cap, vc = {}, {}
    for arm in ARMS:
        cap[arm] = a * math.exp(-b * qc[arm])
        vc[arm] = qe[arm] / cap[arm]
        trace.add(step_id="R3", name=f"Entry capacity, arm {arm}", scope=f"arm {arm}", reference="Eq 7.1, Table 7.6",
                  formula="C = A e^{-B Q_c}", inputs=[TraceInput("Qc", qc[arm], "PCU/h", "R2"),
                                                     TraceInput("A", a, "PCU/h", how), TraceInput("B", b, "h/PCU", how)],
                  substituted=f"{fmt(a)} x exp(-{fmt(b)} x {fmt(qc[arm])}) = {fmt(cap[arm])}; v/c = {fmt(qe[arm])} / "
                              f"{fmt(cap[arm])} = {fmt(vc[arm])}", result=cap[arm], unit="PCU/h",
                  source=MODEL_T76.source.cite(), refdata_ids=ids, settings=(policy.tag("capacity_model"),),
                  errata=("E7-01", "E7-02"))
    total_qe = sum(qe.values())
    combos = {arm: cap[arm] + total_qe - qe[arm] for arm in ARMS}
    best = max(combos, key=combos.get)
    cr = combos[best]
    trace.add(step_id="R4", name="Roundabout capacity", scope=SCOPE, reference="Table 7.12",
              formula="C_r = \\max_i (C_i + \\sum_{j \\ne i} Q_{e,j})",
              inputs=[TraceInput(f"Cr{a}", combos[a], "PCU/h", f"C{a} + other entries") for a in ARMS],
              substituted="; ".join(f"Cr{k} = {fmt(v)}" for k, v in combos.items()) + f" -> max Cr{best} = {fmt(cr)}",
              result=cr, unit="PCU/h", source=_cite("R7-09"), refdata_ids=("R7-09",), is_final=True)
    k, e = registry.get("R7-10a").value, registry.get("R7-10b").value
    delay = k * math.exp(e * veh)
    trace.add(step_id="R5", name="Average vehicular delay", scope=SCOPE, reference="Eq 7.4",
              formula="y = 0.8 e^{0.001 x}", inputs=[TraceInput("x (total approach flow)", veh, "veh/h",
                                                                 "sum of entry volumes" if inp.flow_input != "pcu"
                                                                 else "user input")],
              substituted=f"0.8 x exp(0.001 x {fmt(veh)}) = {fmt(delay)}", result=delay, unit="s/veh",
              source=_cite("R7-10"), refdata_ids=("R7-10", "R7-10a", "R7-10b"), errata=("E7-04",))
    m = find_band(delay, LOS.bands, "later" if policy.los_boundary == "worse" else "earlier")
    over = [arm for arm in ARMS if vc[arm] > 1]
    los_delay = m.band.label
    trace.add(step_id="R6", name="LOS by delay", scope=SCOPE, reference="Table 7.7", formula="LOS(d)",
              inputs=[TraceInput("d", delay, "s/veh", "R5")],
              substituted=f"{fmt(delay)} -> band '{m.band.printed}' ({m.how}) -> LOS {los_delay}", result=los_delay,
              unit="LOS", source=LOS.source.cite(), refdata_ids=(LOS.id,), settings=(policy.tag("los_boundary"),),
              errata=("E7-03",) if m.how != "inside" else (), is_final=not over)
    los = los_delay
    if over:
        los = "F"
        trace.add(step_id="R7", name="Entry v/c check", scope=SCOPE, reference="Sec. 7.7", formula="v/c_i > 1 -> F",
                  inputs=[TraceInput(f"v/c arm {a}", vc[a], "-", "R3") for a in ARMS],
                  substituted=f"arms {', '.join(map(str, over))} above 1.0 -> LOS F", result="F", unit="LOS",
                  source=_cite("R7-12"), refdata_ids=("R7-12",), settings=(policy.tag("vc_rule"),),
                  errata=("E7-05",), is_final=True)
        issues.append(Issue("W", "entry_over_capacity", f"Entry v/c above 1.0 on arm(s) {', '.join(map(str, over))}: "
                            "LOS F regardless of delay (Sec. 7.7).", SCOPE, "", _cite("R7-12"), ("E7-05",)))
    rows = tuple((f"Arm {a}", qe[a], qc[a], cap[a], vc[a]) for a in ARMS)
    headline = {"LOS": los, "Average delay (s/veh)": delay, "Roundabout capacity Cr (PCU/h)": cr,
                "Total entry flow (PCU/h)": total_qe, "Total approach flow (veh/h)": veh,
                "Highest entry v/c": max(vc.values())}
    return FacilityResult(
        chapter=registry.get("R7-01").source.chapter, facility="roundabout", los=los,
        primary_measure="LOS by average delay (Table 7.7)", primary_value=delay, headline=headline,
        tables=[ResultTable("Entries", ("Arm", "Entry Qe (PCU/h)", "Circulating Qc (PCU/h)", "Entry capacity C (PCU/h)",
                                        "v/c"), rows),
                ResultTable("Roundabout capacity combinations (Table 7.12)", ("Combination", "Cr (PCU/h)"),
                            tuple((f"Cr{a}", combos[a]) for a in ARMS))],
        trace=trace, issues=issues, policy=policy, refdata_version=registry.REFDATA_VERSION,
        method="Indo-HCM 2017, Chapter 7 (Roundabouts) only",
        los_note="LOS from average delay (Eq 7.4, Table 7.7); F if any entry v/c exceeds 1.0.",
        charts=[ChartSeries("entries", "Entry flow and capacity by arm", "Arm", "PCU/h",
                            tuple(f"Arm {a}" for a in ARMS), tuple(cap[a] for a in ARMS), "",
                            "Entry capacity (Eq 7.1) against entry flow.", tuple(qe[a] for a in ARMS), "Entry flow Qe",
                            "Entry capacity C")],
        values={"band": band, "qe": qe, "qc": qc, "a": a, "b": b, "cap": cap, "vc": vc, "combos": combos, "cr": cr,
                "delay": delay, "los_delay": los_delay, "los": los, "approach_veh": veh})
