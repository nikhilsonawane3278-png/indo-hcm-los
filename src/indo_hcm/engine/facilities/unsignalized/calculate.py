"""Chapter 8 calculation: steps C1-C12 of the approved checklist.

No manual value is typed in this module: every coefficient, table and equation
is read from the Chapter 8 registry (Step A). Nothing from Chapter 6 is used.

C1  inputs and base conditions          C7  critical gap, Eq 8.13 (or Annexure 8A value)
C2  PCU factor per class and movement   C8  follow-up time, 60 % of tc
C3  movement flow v                     C9  a and b, Table 8.8
C4  conflicting flow Vc, Eq 8.1-8.12    C10 capacity, Eq 8.14
C5  PLV                                 C11 v/c
C6  tc,base and fLV, Tables 8.6, 8.7    C12 LOS, Table 8.9
"""

from __future__ import annotations

import math

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.facilities.unsignalized.inputs import (
    FOUR_LANE,
    TWO_LANE,
    UnsignalizedInput,
    legs_allowed,
    major_left_turns,
    movements,
    validate,
)
from indo_hcm.engine.facilities.unsignalized.outputs import MovementResult, UnsignalizedResult
from indo_hcm.engine.facilities.unsignalized.policy import DESCRIPTIONS, Chapter8Policy
from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.engine.validation import CalculationError, InputError, Issue, errors
from indo_hcm.refdata import ch08_registry as registry

SITE_8A = "site-specific (Annexure 8A)"
SITE_8B = "site-specific (Annexure 8B)"
TW_MAJOR_THROUGH_PRINTED = "Through movement on major"  # Table 8.3 wording; checked by tests


# --------------------------------------------------------------------------- C2, C3 PCU and flows
def pcu_factor(movement, cls: str, site_pcu) -> tuple[float, str, str]:
    """PCU factor of a class for a movement: (value, Table 8.3 row key, origin). S8-10 for two-wheelers."""
    table = registry.get("R8-03")
    rows = [e for e in table.entries if e.key == cls]
    if not rows:  # two-wheelers: one input class, two Table 8.3 rows (through on major / all other movements)
        split = [e for e in table.entries if e.vehicle_class == cls]
        major_through = movement.road == "major" and movement.turn == "T"
        through = TW_MAJOR_THROUGH_PRINTED
        rows = [e for e in split if (e.applies_to_printed == through) == major_through]
    row = rows[0]
    if row.key in site_pcu:
        return float(site_pcu[row.key]), row.key, SITE_8B
    return row.pcu, row.key, table.id


def movement_flows(trace: StepTrace, inp: UnsignalizedInput, policy: Chapter8Policy) -> dict[int, float]:
    table = registry.get("R8-03")
    moves = movements()
    flows: dict[int, float] = {}
    for n, mv in moves.items():
        counts = inp.volumes.get(n)
        if counts is None:
            flows[n] = 0.0
            continue
        scope = f"movement {n}"
        factors = {cls: pcu_factor(mv, cls, inp.site_pcu) for cls in counts}
        trace.add(step_id="C2", name=f"PCU factors, movement {n}", scope=scope, reference="Table 8.3",
                  formula=r"PCU_k \text{ from Table 8.3}",
                  inputs=[TraceInput(f"PCU[{cls}]", f[0], "PCU/veh", f[2]) for cls, f in factors.items()],
                  substituted=", ".join(f"{cls} -> {f[1]} = {fmt(f[0])}" for cls, f in factors.items()),
                  result={cls: f[0] for cls, f in factors.items()}, unit="PCU/veh", source=table.source.cite(),
                  refdata_ids=(table.id,), settings=(policy.tag("tw_pcu"), policy.tag("heavy_class")),
                  notes=tuple(f"{cls}: {SITE_8B} PCU replaces Table 8.3." for cls, f in factors.items()
                              if f[2] == SITE_8B))
        v = sum(counts[cls] * factors[cls][0] for cls in counts)
        trace.add(step_id="C3", name=f"Flow of movement {n}", scope=scope, reference="Sec. 8.5.2",
                  formula=r"v = \sum n_k \times PCU_k",
                  inputs=[TraceInput(f"n[{cls}]", c, "veh/h", "user input") for cls, c in counts.items()],
                  substituted=(" + ".join(f"{fmt(counts[c])} x {fmt(factors[c][0])}" for c in counts) or "0")
                  + f" = {fmt(v)}",
                  result=v, unit="PCU/h", source=table.source.cite(), refdata_ids=(table.id,))
        flows[n] = v
    return flows


# --------------------------------------------------------------------------- C4 conflicting flow
def _printed_equation(config: str, subject: int):
    return next(f for f in registry.flow_equations() if f.configuration == config
                and f.subject_movement == subject)


def select_conflicting_terms(inp: UnsignalizedInput, policy: Chapter8Policy, subject: int):
    """S8-8 dispatch. Returns (terms [(movement, coefficient)], reference text, refdata ids, notes, errata)."""
    moves = movements()
    printed = _printed_equation(inp.major_configuration, subject)
    terms = [(t.movement, t.coefficient) for t in printed.terms]
    ref, ids, notes, errata = printed.equation_id, [printed.id, printed.equation_id], [], []
    rank = moves[subject].rank_printed
    if inp.major_configuration == TWO_LANE:
        if rank != "3":
            notes.append("Two-lane undivided: major left turns are not channelized and conflict (p. 8-9); "
                         "equation used as printed.")
            ids.append("R8-27b")
            errata.append("E8-26")
        return terms, ref, tuple(ids), tuple(notes), tuple(errata)
    # four-lane divided
    if rank == "3":
        return terms, ref, tuple(ids), ("Rank 3: Eq. 8.5/8.6 as printed in every case (S8-8).",), ()
    two_lane = _printed_equation(TWO_LANE, subject)
    lt_terms = [t for t in two_lane.terms if moves[t.movement].road == "major" and moves[t.movement].turn == "LT"]
    open_lt = [t for t in lt_terms if not inp.channelized(t.movement)]
    errata.append("E8-26")
    if policy.left_turn_rule == "as_printed" or not open_lt:
        state = "channelized or flared" if not open_lt else "not channelized, but S8-8 as_printed keeps the equation"
        notes.append(f"Four-lane divided, major left turn {', '.join(str(t.movement) for t in lt_terms)} "
                     f"{state}: equation as printed.")
        ids.append("R8-27a" if rank == "2" else "R8-27c")
        return terms, ref, tuple(ids), tuple(notes), tuple(errata)
    if rank == "2":
        terms = terms + [(t.movement, t.coefficient) for t in open_lt]
        rule = registry.get("R8-27a")
        ref = f"{printed.equation_id} + " + " + ".join(f"v{t.movement}" for t in open_lt) \
              + f" (Sec. 8.5.3, p. {rule.source.manual_page})"
        notes.append(f"Four-lane divided, major left turn {', '.join(str(t.movement) for t in open_lt)} not "
                     f"channelized: left-turn flow added to {printed.equation_id} as the text on p. "
                     f"{rule.source.manual_page} requires (S8-8).")
        ids.append(rule.id)
        return terms, ref, tuple(ids), tuple(notes), tuple(errata)
    # rank 4
    rule = registry.get("R8-27c")
    terms = [(t.movement, t.coefficient) for t in two_lane.terms]
    ref = f"{two_lane.equation_id} (Sec. 8.5.3, p. {rule.source.manual_page})"
    notes.append(f"Four-lane divided, major left turn {', '.join(str(t.movement) for t in open_lt)} not "
                 f"channelized: {two_lane.equation_id} used in place of {printed.equation_id} as the text on p. "
                 f"{rule.source.manual_page} requires (S8-8).")
    return terms, ref, (two_lane.id, two_lane.equation_id, rule.id), tuple(notes), tuple(errata)


def conflicting_flow(trace: StepTrace, inp: UnsignalizedInput, policy: Chapter8Policy, subject: int,
                     flows: dict[int, float]):
    terms, ref, ids, notes, errata = select_conflicting_terms(inp, policy, subject)
    vc = sum(c * flows[m] for m, c in terms)
    src = registry.get(ids[0]).source.cite()
    lane = registry.get("R8-27d")
    trace.add(step_id="C4", name="Conflicting flow Vc", scope=f"movement {subject}", reference=ref,
              formula=rf"V_{{c,{subject}}} = " + " + ".join(
                  (f"{fmt(c)}" if c != 1 else "") + f"v_{{{m}}}" for m, c in terms),
              inputs=[TraceInput(f"v{m}", flows[m], "PCU/h", "step C3") for m, _ in terms],
              substituted=" + ".join((f"{fmt(c)} x " if c != 1 else "") + fmt(flows[m]) for m, c in terms)
              + f" = {fmt(vc)}",
              result=vc, unit="PCU/h", source=src, refdata_ids=ids,
              settings=(policy.tag("left_turn_rule"), policy.tag("lane_specific")), errata=errata + ("E8-23",),
              notes=notes + (f"Lane-specific conflict ({lane.source.cite()}) not applied: no lane split is given "
                             "(S8-13).",))
    return vc, terms, ref


# --------------------------------------------------------------------------- C5 PLV
def large_vehicle_share(trace: StepTrace, inp: UnsignalizedInput, policy: Chapter8Policy, subject: int,
                        terms) -> float:
    moves = movements()
    large = set(policy.large_classes())
    num = den = 0.0
    parts = []
    for m, coef in terms:
        w = coef if policy.plv_weights == "weighted" else 1
        counts = inp.volumes.get(m, {})
        for cls, n in counts.items():
            q = n if policy.plv_basis == "vehicles" else n * pcu_factor(moves[m], cls, inp.site_pcu)[0]
            den += w * q
            if cls in large:
                num += w * q
        parts.append(m)
    scope = f"movement {subject}"
    defn = registry.get("R8-18")
    if den == 0:
        raise CalculationError(Issue("E", "plv_undefined", "PLV cannot be computed: the conflicting streams carry no "
                                     "vehicles.", scope, source=defn.source.cite()))
    share = num / den
    plv = share * 100 if policy.plv_units == "percent" else share
    unit = "%" if policy.plv_units == "percent" else "proportion"
    trace.add(step_id="C5", name="Proportion of large vehicles PLV", scope=scope, reference="Eq 8.13 legend",
              formula=r"P_{LV} = \frac{\sum \text{large vehicles}}{\sum \text{all vehicles}}"
              + (r"\times 100" if policy.plv_units == "percent" else ""),
              inputs=[TraceInput("large", num, policy.plv_basis, f"movements {parts}"),
                      TraceInput("all", den, policy.plv_basis, f"movements {parts}")],
              substituted=f"{fmt(num)} / {fmt(den)}" + (" x 100" if policy.plv_units == "percent" else "")
              + f" = {fmt(plv)}",
              result=plv, unit=unit, source=defn.source.cite(), refdata_ids=(defn.id,),
              settings=(policy.tag("plv_units"), policy.tag("large_vehicle_set"), policy.tag("plv_basis"),
                        policy.tag("plv_weights")),
              errata=("E8-06",),
              notes=(f"Large-vehicle classes (S8-2): {', '.join(policy.large_classes())}.",
                     "Conflicting streams = the movements in this movement's Vc equation (S8-9)."))
    return plv


# --------------------------------------------------------------------------- C6-C10 gap and capacity
def gap_parameters(trace: StepTrace, config: str, row: str, scope: str, policy: Chapter8Policy):
    """C6: tc,base (Table 8.6) and fLV (Table 8.7) for the S8-3 column. A blank cell is an error (S8-6)."""
    base_t, flv_t = registry.get("R8-17"), registry.get("R8-19")
    key = f"{config}|{row}"
    base, flv = base_t.value(key, policy.gap_column), flv_t.value(key, policy.gap_column)
    if base is None or flv is None:
        raise CalculationError(Issue("E", "blank_cell", f"Tables 8.6/8.7 give no value for column {policy.gap_column} "
                                     f"in row '{base_t.row_labels_as_printed[key]}' (S8-6).", scope,
                                     source=base_t.source.cite(), errata=("E8-22",)))
    trace.add(step_id="C6", name="Base critical gap and large-vehicle factor", scope=scope,
              reference="Table 8.6, Table 8.7", formula=r"t_{c,base},\ f_{LV}",
              inputs=[TraceInput("row", base_t.row_labels_as_printed[key], "-", "step C1"),
                      TraceInput("column", base_t.column_labels_as_printed[policy.gap_column], "-", "S8-3")],
              substituted=f"tc,base = {base_t.printed(key, policy.gap_column)} s; "
                          f"fLV = {flv_t.printed(key, policy.gap_column)}",
              result={"tc_base": base, "fLV": flv}, unit="s", source=base_t.source.cite(),
              refdata_ids=(base_t.id, flv_t.id), settings=(policy.tag("gap_column"), policy.tag("flv_values"),
                                                           policy.tag("blank_cell")),
              errata=("E8-25",),
              notes=("Standard-car column per the Eq. 8.14 legend ('critical gap of standard passenger cars')."
                     if policy.gap_column == "SC" else
                     f"Non-default column {policy.gap_column} chosen (S8-3); Eq. 8.14 is defined for standard cars.",))
    return base, flv


def critical_gap(trace: StepTrace, scope: str, base: float, flv: float, plv: float, policy: Chapter8Policy) -> float:
    """C7, Eq 8.13. ln(PLV) needs PLV > 0."""
    eq = registry.get("Eq 8.13")
    if plv <= 0:
        raise CalculationError(Issue("E", "plv_zero", "Eq. 8.13 needs ln(PLV), but there are no large vehicles in "
                                     "the conflicting streams (PLV = 0). The manual gives no rule for this case.",
                                     scope, source=eq.source.cite()))
    tc = base + flv * math.log(plv)
    trace.add(step_id="C7", name="Critical gap tc", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("tc,base", base, "s", "step C6"), TraceInput("fLV", flv, "s", "step C6"),
                      TraceInput("PLV", plv, "%" if policy.plv_units == "percent" else "-", "step C5")],
              substituted=f"{fmt(base)} + {fmt(flv)} x ln({fmt(plv)}) = {fmt(tc)}",
              result=tc, unit="s", source=eq.source.cite(), refdata_ids=(eq.id, "R8-17", "R8-19"),
              settings=(policy.tag("plv_units"),), errata=("E8-06", "E8-25"))
    return tc


def site_critical_gap(trace: StepTrace, scope: str, tc: float) -> float:
    rule = registry.get("R8-24")
    trace.add(step_id="C7", name="Critical gap tc (site-specific)", scope=scope, reference="Eq 8A.1",
              formula=registry.get("Eq 8A.1").latex,
              inputs=[TraceInput("tc", tc, "s", "user input, Annexure 8A")],
              substituted=f"tc = {fmt(tc)} s ({SITE_8A}; Eq. 8.13 not used)", result=tc, unit="s",
              source=rule.source.cite(), refdata_ids=(rule.id, "Eq 8A.1"), errata=("E8-24",),
              notes=("Site-specific critical gap from the Occupancy Time Method replaces Tables 8.6/8.7 and Eq. 8.13 "
                     "for this movement.",))
    return tc


def follow_up_time(trace: StepTrace, scope: str, tc: float) -> float:
    share = registry.get("R8-20")
    tf = share.value / 100 * tc
    trace.add(step_id="C8", name="Follow-up time tf", scope=scope, reference="Sec. 8.5",
              formula=r"t_f = 0.6\,t_c", inputs=[TraceInput("tc", tc, "s", "step C7")],
              substituted=f"{share.printed} % x {fmt(tc)} = {fmt(tf)}", result=tf, unit="s",
              source=share.source.cite(), refdata_ids=(share.id,), errata=("E8-18",))
    return tf


def capacity_factors(trace: StepTrace, config: str, row: str, scope: str) -> tuple[float, float]:
    t = registry.get("R8-22")
    a, b = t.value(f"{config}|a", row), t.value(f"{config}|b", row)
    trace.add(step_id="C9", name="Capacity adjustment factors a, b", scope=scope, reference="Table 8.8",
              formula="a, b", inputs=[TraceInput("row", t.column_labels_as_printed[row], "-", "step C1")],
              substituted=f"a = {t.printed(f'{config}|a', row)}, b = {t.printed(f'{config}|b', row)}",
              result={"a": a, "b": b}, unit="-, s", source=t.source.cite(), refdata_ids=(t.id,))
    return a, b


def capacity(trace: StepTrace, scope: str, vc: float, tc: float, tf: float, a: float, b: float) -> float:
    """C10, Eq 8.14 as printed. Vc = 0 makes it 0/0: an error, no limit value is substituted."""
    eq = registry.get("Eq 8.14")
    h = registry.get("R8-21").value
    if vc <= 0:
        raise CalculationError(Issue("E", "vc_zero", "Eq. 8.14 cannot be evaluated with zero conflicting flow "
                                     "(0/0). The manual gives no rule for this case.", scope,
                                     source=eq.source.cite()))
    c = a * vc * math.exp(-vc * (tc - b) / h) / (1 - math.exp(-vc * tf / h))
    trace.add(step_id="C10", name="Capacity", scope=scope, reference=eq.id, formula=eq.latex,
              inputs=[TraceInput("a", a, "-", "step C9"), TraceInput("b", b, "s", "step C9"),
                      TraceInput("Vc", vc, "PCU/h", "step C4"), TraceInput("tc", tc, "s", "step C7"),
                      TraceInput("tf", tf, "s", "step C8")],
              substituted=f"{fmt(a)} x {fmt(vc)} x e^(-{fmt(vc)}({fmt(tc)} - ({fmt(b)}))/{fmt(h)}) / "
                          f"(1 - e^(-{fmt(vc)} x {fmt(tf)}/{fmt(h)})) = {fmt(c)}",
              result=c, unit="PCU/h", source=eq.source.cite(), refdata_ids=(eq.id, "R8-21", "R8-22"),
              errata=("E8-14",), is_final=True)
    return c


def volume_capacity_ratio(trace: StepTrace, scope: str, v: float, c: float) -> float:
    x = v / c
    trace.add(step_id="C11", name="Volume-capacity ratio", scope=scope, reference="Sec. 8.5.6",
              formula=r"v/c", inputs=[TraceInput("v", v, "PCU/h", "step C3"), TraceInput("c", c, "PCU/h", "step C10")],
              substituted=f"{fmt(v)} / {fmt(c)} = {fmt(x)}", result=x, unit="-",
              source=registry.get("R8-29d").source.cite(), refdata_ids=("R8-29d",), is_final=True)
    return x


def level_of_service(trace: StepTrace, scope: str, x: float, policy: Chapter8Policy) -> str:
    table = registry.get("R8-23")
    match = find_band(x, table.bands, "later" if policy.los_boundary == "worse" else "earlier")
    notes = ()
    if match.how != "inside":
        notes = (f"v/c {fmt(x)} is on a {match.how} of Table 8.9; {policy.los_boundary} LOS taken (S8-12).",)
    trace.add(step_id="C12", name="Level of service", scope=scope, reference="Table 8.9", formula="LOS(v/c)",
              inputs=[TraceInput("v/c", x, "-", "step C11")],
              substituted=f"{fmt(x)} -> band '{match.band.printed}' ({match.how}) -> LOS {match.band.label}",
              result=match.band.label, unit="LOS", source=table.source.cite(), refdata_ids=(table.id,),
              settings=(policy.tag("los_boundary"),), errata=("E8-17",) if match.how != "inside" else (),
              notes=notes, is_final=True)
    return match.band.label


# --------------------------------------------------------------------------- orchestration
def _record_inputs(trace: StepTrace, inp: UnsignalizedInput, issues: list[Issue], policy: Chapter8Policy) -> None:
    s83 = registry.get("R8-28a")
    met = {k: v for k, v in inp.base_conditions.items()}
    trace.add(step_id="C1", name="Geometry, analysed movements and base conditions", scope="intersection",
              reference="Sec. 8.3, Sec. 8.5, Table 8.2", formula="-",
              inputs=[TraceInput("legs", inp.legs, "-", "user input"),
                      TraceInput("major street", inp.major_configuration, "-", "user input"),
                      *(TraceInput(f"LT {m} channelized", inp.channelized(m), "-",
                                   "user input" if inp.given_channelization(m) is not None
                                   else "default for configuration") for m in major_left_turns())]
              + [TraceInput(k, v, "met", "user input") for k, v in met.items()],
              substituted=f"{len([i for i in issues if i.severity == 'W'])} warning(s)",
              result="base" if met and all(met.values()) and len(met) == len(registry_base_ids()) else
              ("non-base" if any(v is False for v in met.values()) else "base conditions not confirmed"),
              unit="-", source=s83.source.cite(), refdata_ids=registry_base_ids() + ("R8-02", "R8-29a"),
              settings=(policy.tag("non_base"), policy.tag("rank_impedance")),
              errata=tuple(sorted({e for i in issues for e in i.errata})),
              notes=("Only rank 2-4 movements are analysed (Sec. 8.5): 1 and 4 (right turn from major), 7 and 10 "
                     "(right turn from minor), 8 and 11 (through on minor).",
                     "No impedance between ranks is applied: Chapter 8 gives none (S8-14)."))


def registry_base_ids() -> tuple[str, ...]:
    return tuple(i for i in registry.all_items() if i.startswith("R8-28") and i != "R8-28h") + ("R8-28h",)


def analyze(inp: UnsignalizedInput, policy: Chapter8Policy | None = None) -> UnsignalizedResult:
    policy = policy or Chapter8Policy()
    issues = validate(inp, policy)
    if errors(issues):
        raise InputError(issues)
    trace = StepTrace()
    _record_inputs(trace, inp, issues, policy)
    flows = movement_flows(trace, inp, policy)
    moves = movements()
    three_leg = inp.legs == legs_allowed()[0]
    results: list[MovementResult] = []
    for n, mv in moves.items():
        if mv.analysis_row is None or (three_leg and not mv.in_three_leg):
            continue
        scope = f"movement {n}"
        v = flows[n]
        vc, terms, ref = conflicting_flow(trace, inp, policy, n, flows)
        partial = dict(movement=n, rank=mv.rank_printed, analysis_row=mv.analysis_row, v=v, vc=vc, vc_reference=ref,
                       conflicting_movements=tuple(m for m, _ in terms))
        try:
            if n in inp.site_critical_gap:
                plv, base, flv = None, None, None
                tc = site_critical_gap(trace, scope, float(inp.site_critical_gap[n]))
                tc_source = SITE_8A
            else:
                plv = large_vehicle_share(trace, inp, policy, n, terms)
                base, flv = gap_parameters(trace, inp.major_configuration, mv.analysis_row, scope, policy)
                tc = critical_gap(trace, scope, base, flv, plv, policy)
                tc_source = "Eq 8.13"
            tf = follow_up_time(trace, scope, tc)
            a, b = capacity_factors(trace, inp.major_configuration, mv.analysis_row, scope)
            c = capacity(trace, scope, vc, tc, tf, a, b)
        except CalculationError as exc:
            if v > 0:
                raise
            issues.append(Issue("W", "not_computed", f"Movement {n} has no demand and its capacity cannot be "
                                f"computed: {exc.issue.message}", scope, source=exc.issue.source))
            results.append(MovementResult(**partial, status="not computed", plv=None, tc_base=None, flv=None, tc=None,
                                          tc_source="", tf=None, a=None, b=None, capacity=None, vc_ratio=None,
                                          los=None, note=exc.issue.message))
            continue
        x = volume_capacity_ratio(trace, scope, v, c)
        los = level_of_service(trace, scope, x, policy)
        results.append(MovementResult(**partial, status="computed", plv=plv, tc_base=base, flv=flv, tc=tc,
                                      tc_source=tc_source, tf=tf, a=a, b=b, capacity=c, vc_ratio=x, los=los))
    used = trace.settings_used()
    return UnsignalizedResult(
        movements=results, flows=flows, trace=trace, issues=issues, policy=policy,
        refdata_version=registry.REFDATA_VERSION,
        interpretations={sid: f"{opt} - {DESCRIPTIONS[sid]}" for sid, opt in used.items()},
        errata_cited=trace.errata_cited())
