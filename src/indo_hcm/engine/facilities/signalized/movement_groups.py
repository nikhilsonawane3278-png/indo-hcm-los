"""B1 movement grouping (Table 6.4, Sec. 6.5.4.1) and B5 group volume."""

from __future__ import annotations

from indo_hcm.engine.trace import StepTrace, TraceInput, fmt
from indo_hcm.refdata import registry


def table_6_4_pattern(exclusive_left_lane: bool, exclusive_right_lane: bool) -> object | None:
    """Table 6.4 pattern implied by the lane flags, or None if not one of the three printed patterns."""
    combos = registry.get("R6-12").by_key()
    if exclusive_left_lane and exclusive_right_lane:
        return combos["EXCL_L__T__EXCL_R"]
    if exclusive_left_lane:
        return combos["EXCL_L__SHARED_TR"]
    if not exclusive_right_lane:
        return combos["SHARED_LTR"]
    return None


def default_groups(exclusive_left_lane: bool, exclusive_right_lane: bool,
                   exclusive_right_phase: bool) -> tuple[tuple[str, ...], ...] | None:
    """Group compositions the form proposes. Widths are never proposed except for a single group.

    Sec. 6.5.4.1 (p. 6-9): with an exclusive right-turn phase but no exclusive right-turn lane, the
    right turn 'needs to be analyzed by treating it as a separate entity'.
    """
    pattern = table_6_4_pattern(exclusive_left_lane, exclusive_right_lane)
    if pattern is None:
        return None
    groups = list(pattern.groups)
    if exclusive_right_phase and not exclusive_right_lane:
        groups = [tuple(m for m in g if m != "R") for g in groups]
        groups = [g for g in groups if g] + [("R",)]
    return tuple(groups)


def record_grouping(trace: StepTrace, approach, policy) -> None:
    """B1: record the movement groups used for an approach and how they relate to Table 6.4."""
    src = registry.get("R6-12").source
    proposed = default_groups(approach.exclusive_left_lane, approach.exclusive_right_lane,
                              approach.exclusive_right_phase)
    used = tuple(g.movements for g in approach.groups)
    notes = []
    if proposed is None:
        notes.append("Lane arrangement is not one of the three Table 6.4 patterns; groups as entered by the user.")
    elif sorted(map(sorted, used)) == sorted(map(sorted, proposed)):
        notes.append("Groups match the Table 6.4 pattern for this lane arrangement"
                     + (" with the right turn as a separate entity (Sec. 6.5.4.1)."
                        if approach.exclusive_right_phase and not approach.exclusive_right_lane else "."))
    else:
        notes.append(f"Groups entered differ from the proposed pattern {proposed}; the user's groups are used.")
    trace.add(
        step_id="B1", name="Movement groups", scope=f"approach {approach.id}", reference="Table 6.4",
        formula="Movements permitted in the same phase and discharging together form one movement group",
        inputs=[TraceInput("exclusive left lane", approach.exclusive_left_lane, "-", "user input"),
                TraceInput("exclusive right lane", approach.exclusive_right_lane, "-", "user input"),
                TraceInput("exclusive right phase", approach.exclusive_right_phase, "-", "user input")],
        substituted="; ".join(f"{g.id}: {'+'.join(g.movements)} (w = {fmt(g.width)} m)" for g in approach.groups),
        result=len(approach.groups), unit="groups", source=src.cite(), refdata_ids=("R6-12",),
        notes=tuple(notes),
    )


def group_volume(trace: StepTrace, group, flows: dict[str, float], approach_id: str,
                 settings: tuple[tuple[str, str], ...], errata: tuple[str, ...]) -> float:
    """B5: volume of a movement group = sum of its movements' flows (Sec. 6.5.4.1)."""
    parts = [(m, flows.get(m, 0.0)) for m in group.movements]
    v = sum(x for _, x in parts)
    trace.add(
        step_id="B5", name="Movement group volume", scope=f"group {group.id}", reference="Sec. 6.5.4.1",
        formula=r"v_i = \sum v_{movement}",
        inputs=[TraceInput(f"v_{m}", x, "PCU/h", "step B4") for m, x in parts],
        substituted=" + ".join(fmt(x) for _, x in parts) + f" = {fmt(v)}",
        result=v, unit="PCU/h", source=registry.get("R6-12").source.cite(), refdata_ids=("R6-12",),
        settings=settings, errata=errata,
        notes=("'the corresponding volume used in analysis is the sum of the individual volumes' (p. 6-8).",),
    )
    return v
