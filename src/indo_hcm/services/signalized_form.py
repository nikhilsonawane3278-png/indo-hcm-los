"""Chapter 6 form model: plain, JSON-ready values that the app edits and SQLite stores.

The form is the user's raw input with units, exactly as entered (analyses.inputs_json). It is
converted into the engine's frozen input dataclasses only here, so the app never touches the
engine. Field names follow the engine's input dataclasses; units are in FIELD_SPECS.
"""

from __future__ import annotations

import copy
from dataclasses import fields
from typing import Any

from indo_hcm.engine.facilities.signalized.inputs import (
    FIELD_HELP,
    MOVEMENTS,
    SURGE_LEVELS,
    ApproachInput,
    MovementGroupInput,
    Phase,
    SignalizedInput,
    prefill_effective_green,
)
from indo_hcm.engine.facilities.signalized.movement_groups import default_groups
from indo_hcm.refdata import registry

VOLUME_MODES = ("pcu", "classified")

# Optional engine fields: blank in the form means "not given" (None), never a guessed value.
APPROACH_OPTIONAL = ("lanes", "land_use", "bus_blockage_time", "surge_level", "surge_ratio")
GROUP_OPTIONAL = ("effective_green", "wr", "bus_blockage_applies", "surge_duration")
APPROACH_FLAGS = ("exclusive_left_lane", "exclusive_right_lane", "exclusive_right_phase", "bus_stop_within_75m",
                  "bus_bay", "buses_hinder_discharge", "anticipation_effect", "flare_effect")


def _cite(rid: str) -> str:
    return registry.get(rid).source.cite()


def vehicle_classes() -> list[dict[str, str]]:
    """Table 6.3 classes with the printed PCU (for labels only; the engine reads the registry)."""
    return [{"key": k, "label": e.label_as_printed, "pcu": e.pcu_printed}
            for k, e in registry.get("R6-02").by_key().items()]


def land_uses() -> list[dict[str, str]]:
    t = registry.get("R6-07")
    return [{"key": c, "label": t.column_labels_as_printed[c], "tb": t.cells[("tb", c)]} for c in t.columns]


def surge_levels() -> list[dict[str, str]]:
    return [{"key": k, "label": f"{k} (SR {registry.get(rid).printed})"} for k, rid in SURGE_LEVELS.items()]


def manual_hints() -> dict[str, dict[str, str]]:
    """Printed values the form shows as hints or placeholders, with their sources."""
    def hint(rid):
        c = registry.get(rid)
        return {"value": c.printed, "unit": c.unit, "source": c.source.cite(), "id": rid}
    return {"analysis_period": hint("R6-04"), "wr": hint("R6-08a"), "rt_width": hint("R6-08c"),
            "tb": hint("R6-06a"), "width_low": hint("R6-05a"), "width_high": hint("R6-05b"),
            "nB_max": hint("R6-06d"), "bus_stop_distance": hint("R6-06e"), "pcu_share_limit": hint("R6-03")}


FIELD_SPECS: dict[str, dict[str, str]] = {
    # key: label, unit, help (help text from the engine's FIELD_HELP where it exists)
    "name": {"label": "Intersection name", "unit": "", "help": ""},
    "cycle_length": {"label": "Cycle length C", "unit": "s", "help": FIELD_HELP["cycle_length"]},
    "analysis_period": {"label": "Analysis period T", "unit": "h", "help": FIELD_HELP["analysis_period"]
                        + " Leave blank to use the manual's value."},
    "lost_time": {"label": "Total lost time L", "unit": "s", "help": FIELD_HELP["lost_time"]},
    "green": {"label": "Green G", "unit": "s", "help": "Displayed green time of the phase."},
    "amber": {"label": "Amber", "unit": "s", "help": "Change interval of the phase."},
    "all_red": {"label": "All-red", "unit": "s", "help": "Clearance interval of the phase."},
    "width": {"label": "Approach width w", "unit": "m", "help": FIELD_HELP["width"]},
    "phf": {"label": "PHF", "unit": "", "help": FIELD_HELP["phf"]},
    "lanes": {"label": "Number of lanes", "unit": "", "help": "Optional; recorded with the inputs."},
    "buses_per_hour": {"label": "Buses stopping nB", "unit": "buses/h", "help": FIELD_HELP["buses_per_hour"]},
    "bus_blockage_time": {"label": "Bus blockage time tb", "unit": "s",
                          "help": "Used only when S11 = user value."},
    "surge_ratio": {"label": "Surge ratio SR", "unit": "", "help": "Used only by the Annexure 6G method (S7)."},
    "group_width": {"label": "Group width", "unit": "m", "help": FIELD_HELP["group_width_rt"]},
    "effective_green": {"label": "Effective green g", "unit": "s", "help": FIELD_HELP["effective_green"]},
    "initial_queue": {"label": "Initial queue Qb", "unit": "PCU", "help": FIELD_HELP["initial_queue"]},
    "wr": {"label": "wr (standing right-turners)", "unit": "m",
           "help": "Width blocked by standing right-turn vehicles. Blank = manual default."},
    "surge_duration": {"label": "Surge duration TR", "unit": "s", "help": "Annexure 6G method only (S7)."},
}


# --- blank pieces ---------------------------------------------------------------------------

def new_phase(index: int) -> dict[str, Any]:
    return {"id": f"P{index}", "green": 25.0, "amber": 3.0, "all_red": 0.0}


def new_group(gid: str, movements=("L", "T", "R"), width: float = 7.0, phases=("P1",),
              effective_green: float | None = None) -> dict[str, Any]:
    return {"id": gid, "movements": list(movements), "width": width, "phases": list(phases),
            "effective_green": effective_green, "initial_queue": 0.0, "wr": None,
            "bus_blockage_applies": None, "surge_duration": None}


def new_approach(aid: str, phase_id: str = "P1") -> dict[str, Any]:
    a = {"id": aid, "width": 7.0, "phf": 0.9, "lanes": None, "volume_mode": "pcu",
         "volumes_pcu": {m: 0.0 for m in MOVEMENTS},
         "volumes_classified": {m: {c["key"]: 0.0 for c in vehicle_classes()} for m in MOVEMENTS},
         "buses_per_hour": 0.0, "land_use": None, "bus_blockage_time": None, "surge_level": None,
         "surge_ratio": None, "groups": [new_group(aid, width=7.0, phases=(phase_id,))]}
    a.update({f: False for f in APPROACH_FLAGS})
    a["buses_hinder_discharge"] = True
    return a


def blank_form() -> dict[str, Any]:
    phases = [new_phase(i) for i in range(1, 5)]
    approaches = [new_approach(aid, f"P{i}") for i, aid in enumerate(("NB", "EB", "SB", "WB"), start=1)]
    form = {"name": "", "location": "", "notes": "", "cycle_length": 112.0, "analysis_period": None,
            "lost_time": None, "phases": phases, "approaches": approaches}
    return prefill_all_effective_greens(form)


# --- prefill and suggestions ----------------------------------------------------------------

def prefill_g(form: dict[str, Any], group: dict[str, Any]) -> float | None:
    """S3 pre-fill: G - amber of the group's phase. None if the group has not exactly one known phase."""
    if len(group.get("phases") or []) != 1:
        return None
    for p in form.get("phases", []):
        if p["id"] == group["phases"][0]:
            return prefill_effective_green(Phase(p["id"], float(p["green"]), float(p["amber"]),
                                                 float(p.get("all_red") or 0.0)))
    return None


def prefill_all_effective_greens(form: dict[str, Any], only_blank: bool = False) -> dict[str, Any]:
    out = copy.deepcopy(form)
    for a in out["approaches"]:
        for g in a["groups"]:
            if only_blank and g.get("effective_green") is not None:
                continue
            g["effective_green"] = prefill_g(out, g)
    return out


def suggest_groups(approach: dict[str, Any]) -> list[tuple[str, ...]] | None:
    """Group compositions proposed from Table 6.4 and Sec. 6.5.4.1 for the lane flags; None if not a printed pattern."""
    groups = default_groups(bool(approach.get("exclusive_left_lane")), bool(approach.get("exclusive_right_lane")),
                            bool(approach.get("exclusive_right_phase")))
    return None if groups is None else [tuple(g) for g in groups]


# --- form <-> engine input ------------------------------------------------------------------

class FormError(ValueError):
    """The form cannot be turned into engine inputs (a required number is blank or not a number)."""

    def __init__(self, problems: list[dict[str, str]]):
        self.problems = problems
        super().__init__("; ".join(f"[{p['scope']}] {p['message']}" for p in problems))


def _num(value, scope, label, problems, required=True):
    if value is None or value == "":
        if required:
            problems.append({"scope": scope, "field": label, "message": f"{label} is required."})
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        problems.append({"scope": scope, "field": label, "message": f"{label} must be a number."})
        return None


def _volumes(a: dict[str, Any]):
    """Volumes for the chosen mode only; zero entries are dropped (a missing movement has no volume)."""
    if a.get("volume_mode", "pcu") == "classified":
        by_m = {}
        for m, by_cls in (a.get("volumes_classified") or {}).items():
            counts = {c: float(n) for c, n in by_cls.items() if n not in (None, "") and float(n) != 0}
            if counts:
                by_m[m] = counts
        return None, by_m
    return {m: float(v) for m, v in (a.get("volumes_pcu") or {}).items()
            if v not in (None, "") and float(v) != 0}, None


def build_input(form: dict[str, Any]) -> SignalizedInput:
    """Engine input from the form. Raises FormError for blanks in required numbers; every other
    check is the engine's own validation (inputs.validate), so rules live in one place."""
    problems: list[dict[str, str]] = []
    phases = []
    for p in form.get("phases", []):
        sc = f"phase {p.get('id', '?')}"
        phases.append(Phase(str(p.get("id", "")), _num(p.get("green"), sc, "Green G", problems),
                            _num(p.get("amber"), sc, "Amber", problems),
                            _num(p.get("all_red", 0.0), sc, "All-red", problems)))
    approaches = []
    for a in form.get("approaches", []):
        sc = f"approach {a.get('id', '?')}"
        groups = []
        for g in a.get("groups", []):
            gs = f"group {g.get('id', '?')}"
            groups.append(MovementGroupInput(
                id=str(g.get("id", "")), movements=tuple(g.get("movements") or ()),
                width=_num(g.get("width"), gs, "Group width", problems), phases=tuple(g.get("phases") or ()),
                effective_green=_num(g.get("effective_green"), gs, "Effective green g", problems, required=False),
                initial_queue=_num(g.get("initial_queue", 0.0), gs, "Initial queue Qb", problems),
                wr=_num(g.get("wr"), gs, "wr", problems, required=False),
                bus_blockage_applies=g.get("bus_blockage_applies"),
                surge_duration=_num(g.get("surge_duration"), gs, "Surge duration TR", problems, required=False)))
        try:
            vol_pcu, vol_cls = _volumes(a)
        except (TypeError, ValueError):
            problems.append({"scope": sc, "field": "volumes", "message": "Volumes must be numbers."})
            vol_pcu, vol_cls = {}, None
        lanes = a.get("lanes")
        approaches.append(ApproachInput(
            id=str(a.get("id", "")), width=_num(a.get("width"), sc, "Approach width w", problems),
            groups=tuple(groups), phf=_num(a.get("phf"), sc, "PHF", problems),
            volumes_pcu=vol_pcu, volumes_classified=vol_cls,
            lanes=None if lanes in (None, "") else int(lanes),
            **{f: bool(a.get(f, f == "buses_hinder_discharge")) for f in APPROACH_FLAGS},
            buses_per_hour=_num(a.get("buses_per_hour", 0.0), sc, "Buses nB", problems),
            land_use=a.get("land_use") or None,
            bus_blockage_time=_num(a.get("bus_blockage_time"), sc, "tb", problems, required=False),
            surge_level=a.get("surge_level") or None,
            surge_ratio=_num(a.get("surge_ratio"), sc, "Surge ratio SR", problems, required=False)))
    cycle = _num(form.get("cycle_length"), "intersection", "Cycle length C", problems)
    T = _num(form.get("analysis_period"), "intersection", "Analysis period T", problems, required=False)
    L = _num(form.get("lost_time"), "intersection", "Lost time L", problems, required=False)
    if problems:
        raise FormError(problems)
    return SignalizedInput(name=str(form.get("name", "")).strip(), cycle_length=cycle, phases=tuple(phases),
                           approaches=tuple(approaches), analysis_period=T, lost_time=L,
                           location=str(form.get("location", "")), notes=str(form.get("notes", "")))


def input_to_form(inp: SignalizedInput) -> dict[str, Any]:
    """Form values for an engine input (used for the worked-example presets)."""
    def group(g: MovementGroupInput):
        return {"id": g.id, "movements": list(g.movements), "width": g.width, "phases": list(g.phases),
                "effective_green": g.effective_green, "initial_queue": g.initial_queue, "wr": g.wr,
                "bus_blockage_applies": g.bus_blockage_applies, "surge_duration": g.surge_duration}

    def approach(a: ApproachInput):
        blank = new_approach(a.id)
        d = {f.name: getattr(a, f.name) for f in fields(ApproachInput) if f.name not in ("groups", "volumes_pcu",
                                                                                          "volumes_classified")}
        d["volume_mode"] = "classified" if a.volumes_classified is not None else "pcu"
        d["volumes_pcu"] = {m: float((a.volumes_pcu or {}).get(m, 0.0)) for m in MOVEMENTS}
        d["volumes_classified"] = blank["volumes_classified"]
        for m, by_cls in (a.volumes_classified or {}).items():
            d["volumes_classified"][m].update({c: float(n) for c, n in by_cls.items()})
        d["groups"] = [group(g) for g in a.groups]
        return d

    return {"name": inp.name, "location": inp.location, "notes": inp.notes, "cycle_length": inp.cycle_length,
            "analysis_period": inp.analysis_period, "lost_time": inp.lost_time,
            "phases": [{"id": p.id, "green": p.green, "amber": p.amber, "all_red": p.all_red} for p in inp.phases],
            "approaches": [approach(a) for a in inp.approaches]}
