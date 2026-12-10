"""B15-B21: control delay (Eq. 6.9-6.14) and its aggregation (Eq. 6.15, 6.16).

All constants come from the reference-data registry (R6-13a..e).
"""

from __future__ import annotations

import math

from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, Issue
from indo_hcm.refdata import registry


def _eq(eq_id: str):
    return registry.get(eq_id)


def uniform_delay(trace: StepTrace, scope: str, C: float, g: float, X: float) -> float:
    """B15, Eq. 6.10: d1 = 0.50 C (1 - g/C)^2 / (1 - (g/C) min(X, 1))."""
    k = registry.get("R6-13b")
    gc = g / C
    xm = min(X, 1)
    d1 = k.value * C * (1 - gc) ** 2 / (1 - gc * xm)
    eq = _eq("Eq 6.10")
    trace.add(step_id="B15", name="Uniform delay d1", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("C", C, "s", "user input"), TraceInput("g", g, "s", "step B11"),
                      TraceInput("X", X, "-", "step B12"), TraceInput("0.50", k.value, "-", k.id)],
              substituted=f"{k.printed} x {fmt(C)} x (1 - {fmt(gc)})^2 / (1 - {fmt(gc)} x {fmt(xm)}) = {fmt(d1)}",
              result=d1, unit="s/PCU", source=eq.source.cite(), refdata_ids=(k.id, eq.id))
    return d1


def incremental_delay(trace: StepTrace, scope: str, X: float, T: float, c_si: float,
                      settings: tuple, errata: tuple, note: str) -> float:
    """B16, Eq. 6.11: d2 = 900T[(X - 1) + sqrt((X - 1)^2 + 4X/(cSI T))]."""
    k900, k4 = registry.get("R6-13c"), registry.get("R6-13e")
    d2 = k900.value * T * ((X - 1) + math.sqrt((X - 1) ** 2 + k4.value * X / (c_si * T)))
    eq = _eq("Eq 6.11")
    trace.add(step_id="B16", name="Incremental delay d2", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("X", X, "-", "step B12"), TraceInput("T", T, "h", "input / R6-04"),
                      TraceInput("cSI", c_si, "PCU/h", "S2"), TraceInput("900", k900.value, "s/h", k900.id),
                      TraceInput("4", k4.value, "-", k4.id)],
              substituted=(f"{k900.printed} x {fmt(T)} x [({fmt(X)} - 1) + sqrt(({fmt(X)} - 1)^2 + "
                           f"{k4.printed} x {fmt(X)}/({fmt(c_si)} x {fmt(T)}))] = {fmt(d2)}"),
              result=d2, unit="s/PCU", source=eq.source.cite(), refdata_ids=(k900.id, k4.id, eq.id),
              settings=settings, errata=errata, notes=(note,))
    return d2


def queue_duration(trace: StepTrace, scope: str, Qb: float, T: float, X: float, c_si: float,
                   settings: tuple, errata: tuple) -> float:
    """B17a, Eq. 6.13: t = 0 if Qb = 0; min(T, Qb/(cSI[1 - min(1, X)])) otherwise."""
    eq = _eq("Eq 6.13")
    notes = []
    if Qb == 0:
        t, sub = 0.0, "Qb = 0, so t = 0"
    else:
        denom = c_si * (1 - min(1, X))
        if denom == 0:
            t = T
            sub = f"Qb = {fmt(Qb)} and min(1, X) = 1: Qb/(cSI x 0) is unbounded, so t = min(T, unbounded) = T"
            notes.append("Evaluated as the limit of the printed min(); no other rule applied.")
        else:
            t = min(T, Qb / denom)
            sub = f"min({fmt(T)}, {fmt(Qb)}/({fmt(c_si)} x [1 - {fmt(min(1, X))}])) = {fmt(t)}"
    trace.add(step_id="B17", name="Duration of unmet demand t", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("Qb", Qb, "PCU", "user input"), TraceInput("T", T, "h", "input / R6-04"),
                      TraceInput("X", X, "-", "step B12"), TraceInput("cSI", c_si, "PCU/h", "S2")],
              substituted=sub, result=t, unit="h", source=eq.source.cite(), refdata_ids=(eq.id,),
              settings=settings, errata=errata, notes=tuple(notes))
    return t


def demand_parameter(trace: StepTrace, scope: str, Qb: float, T: float, X: float, c: float, t: float) -> float:
    """B17b, Eq. 6.14: u = 0 if t < T; 1 - cT/(Qb[1 - min(1, X)]) otherwise.

    The printed equation uses lower-case c here (movement-group capacity), not cSI.
    """
    eq = _eq("Eq 6.14")
    if t < T:
        u, sub = 0.0, f"t = {fmt(t)} < T = {fmt(T)}, so u = 0"
    else:
        denom = Qb * (1 - min(1, X))
        if denom == 0:
            raise CalculationError(Issue(
                "E", "eq_6_14_undefined",
                f"Eq. 6.14 cannot be evaluated: Qb = {fmt(Qb)} > 0 with X = {fmt(X)} >= 1 makes "
                "Qb[1 - min(1, X)] = 0. The manual gives no rule for this case, so d3 and the control delay "
                "are not computed (erratum E6-18).", scope, "initial_queue", eq.source.cite(), ("E6-18",)))
        u = 1 - c * T / denom
        if u < 0:
            raise CalculationError(Issue(
                "E", "eq_6_14_negative",
                f"Eq. 6.14 as printed gives u = {fmt(u)} < 0 (1 - {fmt(c)} x {fmt(T)}/({fmt(Qb)} x "
                f"[1 - {fmt(min(1, X))}])), which would make the initial-queue delay d3 negative. The result is "
                "not computed and no corrected form is substituted (erratum E6-18).", scope, "initial_queue",
                eq.source.cite(), ("E6-18",)))
        sub = f"1 - {fmt(c)} x {fmt(T)}/({fmt(Qb)} x [1 - {fmt(min(1, X))}]) = {fmt(u)}"
    trace.add(step_id="B17", name="Demand parameter u", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("t", t, "h", "step B17"), TraceInput("T", T, "h", "input / R6-04"),
                      TraceInput("c", c, "PCU/h", "step B11"), TraceInput("Qb", Qb, "PCU", "user input")],
              substituted=sub, result=u, unit="-", source=eq.source.cite(), refdata_ids=(eq.id,),
              notes=("Eq. 6.14 prints lower-case c (movement-group capacity).",))
    return u


def initial_queue_delay(trace: StepTrace, scope: str, Qb: float, u: float, t: float, c_si: float, T: float,
                        settings: tuple, errata: tuple) -> float:
    """B18, Eq. 6.12: d3 = 0 if Qb = 0; 1800 Qb (1 + u) t/(cSI T) otherwise."""
    k = registry.get("R6-13d")
    eq = _eq("Eq 6.12")
    if Qb == 0:
        d3, sub = 0.0, "Qb = 0, so d3 = 0"
    else:
        d3 = k.value * Qb * (1 + u) * t / (c_si * T)
        sub = f"{k.printed} x {fmt(Qb)} x (1 + {fmt(u)}) x {fmt(t)}/({fmt(c_si)} x {fmt(T)}) = {fmt(d3)}"
    trace.add(step_id="B18", name="Initial queue delay d3", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("Qb", Qb, "PCU", "user input"), TraceInput("u", u, "-", "step B17"),
                      TraceInput("t", t, "h", "step B17"), TraceInput("cSI", c_si, "PCU/h", "S2"),
                      TraceInput("T", T, "h", "input / R6-04"), TraceInput("1800", k.value, "s/h", k.id)],
              substituted=sub, result=d3, unit="s/PCU", source=eq.source.cite(), refdata_ids=(k.id, eq.id),
              settings=settings, errata=errata)
    return d3


def adjusted_uniform_delay(d1: float) -> float:
    """The first term of Eq. 6.9, 0.9 d1 (R6-13a). Reported separately for the delay breakdown chart."""
    return registry.get("R6-13a").value * d1


def control_delay(trace: StepTrace, scope: str, d1: float, d2: float, d3: float) -> float:
    """B19, Eq. 6.9: d = 0.9 d1 + d2 + d3."""
    k = registry.get("R6-13a")
    d1_term = adjusted_uniform_delay(d1)
    d = d1_term + d2 + d3
    eq = _eq("Eq 6.9")
    trace.add(step_id="B19", name="Control delay d", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("d1", d1, "s/PCU", "step B15"), TraceInput("d2", d2, "s/PCU", "step B16"),
                      TraceInput("d3", d3, "s/PCU", "step B18"), TraceInput("0.9", k.value, "-", k.id)],
              substituted=f"{k.printed} x {fmt(d1)} + {fmt(d2)} + {fmt(d3)} = {fmt(d1_term)} + {fmt(d2)} + "
                          f"{fmt(d3)} = {fmt(d)}",
              result=d, unit="s/PCU", source=eq.source.cite(), refdata_ids=(k.id, eq.id), is_final=True)
    return d


def weighted_delay(trace: StepTrace, step_id: str, eq_id: str, scope: str, name: str,
                   parts: list[tuple[str, float, float]], settings: tuple, errata: tuple) -> float:
    """B20 (Eq. 6.15) and B21 (Eq. 6.16): volume-weighted average delay."""
    eq = _eq(eq_id)
    total_v = sum(v for _, _, v in parts)
    d = sum(dd * v for _, dd, v in parts) / total_v
    trace.add(step_id=step_id, name=name, scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput(f"d[{k}], V[{k}]", (dd, v), "s/PCU, PCU/h", "earlier steps") for k, dd, v in parts],
              substituted="(" + " + ".join(f"{fmt(dd)} x {fmt(v)}" for _, dd, v in parts)
                          + f") / ({' + '.join(fmt(v) for _, _, v in parts)}) = {fmt(d)}",
              result=d, unit="s/PCU", source=eq.source.cite(), refdata_ids=(eq.id,), settings=settings,
              errata=errata, is_final=True)
    return d
