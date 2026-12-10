"""Chapter 8 (unsignalized intersections) services: form model, settings, analysis, history and
trace presentation. Plain data in and out; the app never touches the engine.

Chapter 8 is kept apart from Chapter 6: this module imports only the Chapter 8 engine and the
Chapter 8 registry. Analyses are stored in the same SQLite tables with facility = "unsignalized".
"""

from __future__ import annotations

import copy
import math
from dataclasses import asdict, fields, replace
from typing import Any

import indo_hcm
from indo_hcm.engine.facilities.unsignalized import analyze
from indo_hcm.engine.facilities.unsignalized.inputs import (
    BASE_CONDITION_IDS,
    CONFIGURATIONS,
    FIELD_HELP,
    UnsignalizedInput,
    input_classes,
    major_left_turns,
    movements,
    validate,
)
from indo_hcm.engine.facilities.unsignalized.policy import (
    APPROVED_DEFAULT,
    DESCRIPTIONS,
    OPTIONS,
    SETTING_IDS,
    Chapter8Policy,
)
from indo_hcm.engine.validation import CalculationError, InputError
from indo_hcm.refdata import ch08_registry as registry
from indo_hcm.services.analysis_service import IssueView, Outcome, _jsonable, _view, step_dicts
from indo_hcm.services.examples_ch08 import PRESETS
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection

FACILITY = "unsignalized"
SUB_TYPE = "ch8"
PRIMARY_MEASURE = "Highest movement v/c (Table 8.9 LOS of that movement)"
LEVEL = {"E": "error", "W": "warning"}

# --------------------------------------------------------------------------- reference lists for the form
CLASS_LABELS = {"TW": "Two-wheeler", "AUTO": "Auto rickshaw", "SC": "Small/standard car", "BC": "Big car / van",
                "LCV": "LCV", "BUS": "Bus", "TAT": "2/3-axle HCV", "MAT": "Multi-axle HCV", "TRAC": "Tractor",
                "TRAC_TRAILER": "Tractor with trailer", "CY": "Cycle", "CY_RICK": "Cycle rickshaw",
                "ADV": "Animal drawn vehicle"}
CONFIG_LABELS = {"FOUR_LANE_DIVIDED": "Four-lane divided", "TWO_LANE_UNDIVIDED": "Two-lane undivided"}
MOVEMENT_LABELS = {"RT": "right turn", "T": "through", "LT": "left turn"}


def vehicle_classes() -> list[dict[str, str]]:
    return [{"key": k, "label": CLASS_LABELS[k]} for k in input_classes()]


def movement_list(legs: int = 4) -> list[dict[str, Any]]:
    out = []
    for n, m in movements().items():
        if legs == 3 and not m.in_three_leg:
            continue
        out.append({"number": n, "label": f"{n}: {m.road} {MOVEMENT_LABELS[m.turn]} (approach {m.approach})",
                    "rank": m.rank_printed or "not ranked", "analysed": m.analysis_row is not None})
    return out


def base_conditions() -> list[dict[str, str]]:
    return [{"id": k, "text": registry.get(k).text_as_printed, "summary": registry.get(k).summary}
            for k in BASE_CONDITION_IDS]


def pcu_rows() -> list[dict[str, Any]]:
    return [{"key": e.key, "label": e.label_as_printed + (f" ({e.applies_to_printed})" if e.applies_to_printed
                                                          else ""), "pcu": e.pcu}
            for e in registry.get("R8-03").entries]


def field_help() -> dict[str, str]:
    return dict(FIELD_HELP)


# --------------------------------------------------------------------------- form
def blank_form(legs: int = 4) -> dict[str, Any]:
    return {"name": "", "location": "", "notes": "", "legs": legs, "major_configuration": "FOUR_LANE_DIVIDED",
            "lt3_channelized": None, "lt6_channelized": None,
            "base_conditions": {k: None for k in BASE_CONDITION_IDS},
            "volumes": {str(m["number"]): {c: 0 for c in input_classes()} for m in movement_list(legs)},
            "site_critical_gap": {}, "site_pcu": {}}


def input_to_form(inp: UnsignalizedInput) -> dict[str, Any]:
    form = blank_form(inp.legs)
    form.update(name=inp.name, location=inp.location, notes=inp.notes, legs=inp.legs,
                major_configuration=inp.major_configuration, lt3_channelized=inp.lt3_channelized,
                lt6_channelized=inp.lt6_channelized,
                site_critical_gap={str(k): v for k, v in inp.site_critical_gap.items()},
                site_pcu=dict(inp.site_pcu))
    for k, v in inp.base_conditions.items():
        form["base_conditions"][k] = v
    for m, counts in inp.volumes.items():
        row = form["volumes"].setdefault(str(m), {c: 0 for c in input_classes()})
        row.update(counts)
    return form


def presets() -> dict[str, str]:
    return {k: label for k, (label, _) in PRESETS.items()}


def preset_form(key: str) -> dict[str, Any]:
    return input_to_form(PRESETS[key][1]())


class FormError(ValueError):
    def __init__(self, problems: list[dict[str, str]]):
        self.problems = problems
        super().__init__("; ".join(p["message"] for p in problems))


def _number(value, label, scope, problems):
    if value is None or value == "":
        return 0
    try:
        x = float(value)
    except (TypeError, ValueError):
        problems.append({"scope": scope, "field": label, "message": f"{label} must be a number."})
        return 0
    return int(x) if math.isfinite(x) and x == int(x) else x


def build_input(form: dict[str, Any]) -> UnsignalizedInput:
    problems: list[dict[str, str]] = []
    vols = {}
    for m, counts in form.get("volumes", {}).items():
        row = {c: _number(n, f"{c} count", f"movement {m}", problems) for c, n in counts.items()}
        row = {c: n for c, n in row.items() if n != 0}
        if row:
            vols[int(m)] = row
    site_tc = {int(m): _number(v, "critical gap", f"movement {m}", problems)
               for m, v in form.get("site_critical_gap", {}).items() if v not in (None, "")}
    site_pcu = {k: _number(v, "PCU", k, problems) for k, v in form.get("site_pcu", {}).items() if v not in (None, "")}
    try:
        legs = int(form.get("legs"))
    except (TypeError, ValueError):
        problems.append({"scope": "intersection", "field": "legs", "message": "Number of legs must be 3 or 4."})
        legs = 0
    if problems:
        raise FormError(problems)
    bc = {k: bool(v) for k, v in form.get("base_conditions", {}).items() if v is not None}
    return UnsignalizedInput(name=form.get("name") or "Untitled", legs=legs,
                             major_configuration=form.get("major_configuration", ""), volumes=vols,
                             lt3_channelized=form.get("lt3_channelized"), lt6_channelized=form.get("lt6_channelized"),
                             base_conditions=bc, site_critical_gap=site_tc, site_pcu=site_pcu,
                             location=form.get("location", ""), notes=form.get("notes", ""))


# --------------------------------------------------------------------------- settings
OPTION_LABELS: dict[str, dict[str, str]] = {
    "plv_units": {"percent": "Percent (as both worked examples)", "proportion": "Proportion (diagnostic only)"},
    "large_vehicle_set": {"default": "LCV, bus, HCVs, tractors, animal drawn", "user_selected": "User-selected set"},
    "gap_column": {"SC": "Standard car (Eq. 8.14 legend)", "TW": "Two-wheeler", "AUTO": "Auto rickshaw",
                   "BC": "Big car", "LCV": "LCV", "BUS": "Bus", "TAT_MAT": "TAT / MAT"},
    "flv_values": {"table_8_7": "Table 8.7 as printed"},
    "plv_basis": {"vehicles": "Vehicles (as the examples)", "pcu": "PCU"},
    "blank_cell": {"error": "Blank table cell is an error"},
    "non_base": {"warn": "Compute with a warning", "block": "Block the calculation"},
    "left_turn_rule": {"text_pp_8_9_8_11": "Text pp. 8-9, 8-11 (channelization changes four-lane equations)",
                       "as_printed": "Equations as printed"},
    "plv_weights": {"weighted": "Weighted by Vc coefficients (Example 8.6.2)",
                    "unweighted": "Unweighted (Example 8.6.1)"},
    "tw_pcu": {"by_movement": "0.48 major through, 0.34 others"},
    "heavy_class": {"table_8_3_only": "Table 8.3 classes only"},
    "los_boundary": {"worse": "Worse LOS (disclosed)", "better": "Better LOS"},
    "lane_specific": {"not_applied": "Not applied (no method given)"},
    "rank_impedance": {"not_applied": "Not applied (none in Chapter 8)"},
}


def setting_specs() -> list[dict[str, Any]]:
    return [{"key": k, "setting_id": SETTING_IDS[k], "options": OPTIONS[k], "labels": OPTION_LABELS[k],
             "default": getattr(APPROVED_DEFAULT, k), "description": DESCRIPTIONS[SETTING_IDS[k]]} for k in OPTIONS]


def approved_default() -> dict[str, Any]:
    return _jsonable(APPROVED_DEFAULT.as_dict())


def make_policy(values: dict[str, Any] | None) -> Chapter8Policy:
    values = dict(values or {})
    known = {f.name for f in fields(Chapter8Policy)}
    unknown = set(values) - known
    if unknown:
        raise ValueError(f"Unknown setting(s): {sorted(unknown)}")
    if "large_vehicle_classes" in values:
        values["large_vehicle_classes"] = tuple(values["large_vehicle_classes"] or ())
    return Chapter8Policy(**values)


def changed_from_default(values: dict[str, Any]) -> dict[str, Any]:
    return {f"{SETTING_IDS.get(k, 'S8-2')} {k}": v for k, v in make_policy(values).changed_from_default().items()}


# --------------------------------------------------------------------------- analysis
def _form_issues(err: FormError) -> list[IssueView]:
    return [IssueView("E", "form", p["message"], p["scope"], p["field"]) for p in err.problems]


def check(form: dict[str, Any], policy: dict[str, Any] | None = None) -> list[IssueView]:
    try:
        inp = build_input(form)
    except FormError as e:
        return _form_issues(e)
    return [_view(i) for i in validate(inp, make_policy(policy))]


def summarise(result) -> dict[str, Any]:
    computed = [m for m in result.movements if m.status == "computed"]
    worst = max(computed, key=lambda m: m.vc_ratio, default=None)
    return _jsonable({
        "movements": [asdict(m) for m in result.movements],
        "flows": {str(k): v for k, v in result.flows.items()},
        "critical_movement": worst.movement if worst else None,
        "critical_vc": worst.vc_ratio if worst else None,
        "critical_los": worst.los if worst else None,
        "intersection_los_note": result.intersection_los_note,
        "interpretations": result.interpretations,
        "settings_used": result.trace.settings_used(),
        "errata_cited": result.errata_cited,
        "refdata_version": result.refdata_version,
        "method": result.method,
        "step_count": len(result.trace.steps),
    })


def _record(form, policy, result, title) -> repository.AnalysisRecord:
    steps = tuple(
        repository.StepRow(
            seq=s.seq, step_id=s.step_id, title=s.name, scope=s.scope, equation_id=s.reference,
            equation_latex=s.formula, inputs=[_jsonable(asdict(t)) for t in s.inputs], substituted=s.substituted,
            result=_jsonable(s.result), result_unit=s.unit, source_ref=s.source, refdata_ids=s.refdata_ids,
            settings=_jsonable(list(s.settings)), note="\n".join(s.notes), erratum_ids=s.errata,
            is_final=s.is_final)
        for s in result.trace.steps)
    warnings = tuple(repository.WarningRow(LEVEL[i.severity], i.code, i.message, i.scope, i.field, i.source,
                                           tuple(i.errata)) for i in result.issues)
    notes = tuple(repository.WarningRow("info", f"interpretation:{k}", v) for k, v in result.interpretations.items())
    out = summarise(result)
    return repository.AnalysisRecord(
        facility=FACILITY, sub_type=SUB_TYPE, title=title or form.get("name") or "Untitled", inputs=_jsonable(form),
        outputs=out, los=out["critical_los"], primary_measure=PRIMARY_MEASURE, primary_value=out["critical_vc"],
        policy=_jsonable(policy.as_dict()), engine_version=indo_hcm.__version__, data_version=result.refdata_version,
        status="warning" if result.warnings else "ok", steps=steps, warnings=warnings + notes)


def calculate(form: dict[str, Any], policy: dict[str, Any] | None = None, save: bool = True,
              title: str | None = None, db_path: str | None = None, project_id: int | None = None,
              parent_id: int | None = None) -> Outcome:
    try:
        inp = build_input(form)
    except FormError as e:
        return Outcome(False, _form_issues(e), error="The form has non-numeric values.")
    pol = make_policy(policy)
    try:
        result = analyze(inp, pol)
    except InputError as e:
        return Outcome(False, [_view(i) for i in e.issues], error="Input errors block the calculation.")
    except CalculationError as e:
        issues = [_view(i) for i in validate(inp, pol)] + [_view(e.issue)]
        return Outcome(False, issues, error=str(e))
    except ArithmeticError as e:
        return Outcome(False, [IssueView("E", "arithmetic", f"Calculation stopped: {e}.")],
                       error=f"Calculation stopped: {e}.")
    rec = replace(_record(form, pol, result, title), project_id=project_id, parent_id=parent_id)
    outcome = Outcome(True, [_view(i) for i in result.issues], summary=rec.outputs, steps=step_dicts(rec.steps))
    if save:
        with connection(db_path) as conn:
            outcome.analysis_id = repository.save_analysis(conn, rec)
    return outcome


# --------------------------------------------------------------------------- history
def list_saved(limit: int = 50, db_path: str | None = None) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        return repository.list_analyses(conn, facility=FACILITY, limit=limit)


def open_saved(analysis_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    with connection(db_path) as conn:
        rec = repository.get_analysis(conn, analysis_id)
    if rec is None or rec.facility != FACILITY:
        return None
    return {"id": rec.id, "title": rec.title, "form": rec.inputs, "policy": rec.policy, "outputs": rec.outputs,
            "los": rec.los, "primary_value": rec.primary_value, "status": rec.status,
            "warnings": [w.__dict__ for w in rec.warnings], "steps": step_dicts(rec.steps),
            "engine_version": rec.engine_version, "data_version": rec.data_version, "created_at": rec.created_at}


def delete_saved(analysis_id: int, db_path: str | None = None) -> bool:
    with connection(db_path) as conn:
        return repository.delete_analysis(conn, analysis_id)


# --------------------------------------------------------------------------- trace presentation (Step F)
CATEGORIES = (("intersection", "Intersection"), ("movement", "Movements"))
LATEX_MARKS = ("\\", "_", "^")


def split_source(cite: str) -> dict[str, str]:
    parts = [p.strip() for p in cite.split(", ")]
    if len(parts) < 4 or not parts[1].startswith("Ch. ") or not parts[-1].startswith("p. "):
        raise ValueError(f"Not a manual citation: {cite!r}")
    section = parts[2][len("Sec. "):] if parts[2].startswith("Sec. ") else ""
    item_parts = parts[3:-1] if section else parts[2:-1]
    return {"document": parts[0], "chapter": parts[1][len("Ch. "):], "section": section,
            "item": ", ".join(item_parts), "page": parts[-1][len("p. "):], "cite": cite}


def erratum_text(eid: str) -> dict[str, str]:
    e = registry.ERRATA[eid]
    return {"id": e.id, "title": e.title, "description": e.description, "classification": e.classification,
            "handling": e.software_handling,
            "where": "; ".join(f"{loc.item}, p. {loc.manual_page}" for loc in e.locations)}


def setting_text(sid: str, option: str) -> dict[str, str]:
    key, _, value = option.partition("=")
    return {"id": sid, "key": key, "value": value, "description": DESCRIPTIONS[sid]}


def present_step(step: dict[str, Any]) -> dict[str, Any]:
    formula = step["equation_latex"]
    is_latex = any(m in formula for m in LATEX_MARKS)
    head = step["scope"].split(" ", 1)[0]
    return {**step, "category": head, "formula_kind": "latex" if is_latex else "text",
            "source": split_source(step["source_ref"]),
            "settings_text": [setting_text(sid, opt) for sid, opt in step["settings"]],
            "errata_text": [erratum_text(e) for e in step["erratum_ids"]],
            "notes": [n for n in step.get("note", "").split("\n") if n]}


def present(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    shown = [present_step(s) for s in sorted(steps, key=lambda s: s["seq"])]
    out = []
    for key, label in CATEGORIES:
        units: dict[str, list] = {}
        for s in shown:
            if s["category"] == key:
                units.setdefault(s["scope"], []).append(s)
        out.append({"key": key, "label": label, "step_count": sum(len(v) for v in units.values()),
                    "units": [{"scope": sc, "label": sc[0].upper() + sc[1:], "steps": v} for sc, v in units.items()]})
    return out


def los_bands() -> dict[str, Any]:
    t = registry.get("R8-23")
    return {"id": t.id, "table": t.source.item, "name": t.name, "source": t.source.cite(), "notes": list(t.notes),
            "bands": [{"label": b.label, "printed": b.printed, "lower": b.lower, "upper": b.upper} for b in t.bands]}


def chart_data(outputs: dict[str, Any]) -> dict[str, Any]:
    """Stored movement results for the Chapter 8 charts, with the printed Table 8.9 bands. Nothing recalculated."""
    moves = [{"label": f"Movement {m['movement']}", "movement": m["movement"], "v": m["v"],
              "capacity": m["capacity"], "x": m["vc_ratio"], "los": m["los"], "vc": m["vc"],
              "reference": m["vc_reference"]} for m in outputs["movements"] if m["status"] == "computed"]
    bands = los_bands()
    rule = outputs.get("settings_used", {}).get("S8-12", "los_boundary=worse").split("=")[1]
    return {"movements": moves, "vc_bands": bands,
            "vc_caption": f"Bands: {bands['table']} ({bands['source']}). LOS is given per movement only; unshaded "
                          f"strips are gaps between printed bands, where the {rule} LOS is taken (S8-12, E8-17).",
            "capacity_caption": "Demand v and capacity c (Eq. 8.14) of each analysed movement, PCU/h, as stored. "
                                "Movements not computed are omitted."}


__all__ = ["FACILITY", "blank_form", "build_input", "calculate", "check", "chart_data", "present", "preset_form"]


def step_ids(steps: list[dict[str, Any]]) -> list[str]:
    return sorted({s["step_id"] for s in steps}, key=lambda x: int(x[1:]))
