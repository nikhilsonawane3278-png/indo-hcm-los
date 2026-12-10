"""Generic services for the chapters built after Chapter 8 (2-5, 7, 9, 10).

Each chapter supplies a FacilitySpec (form fields, engine entry points, presets, registry). Everything
else is shared: form <-> input, check, calculate, SQLite save and read-back, history, trace
presentation, chart data and the report context. Chapters 6 and 8 keep their own services.
"""

from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field, fields, replace
from typing import Any, Callable

import indo_hcm
from indo_hcm.engine.validation import CalculationError, InputError
from indo_hcm.services.analysis_service import IssueView, Outcome, _jsonable, _view, step_dicts
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection

LEVEL = {"E": "error", "W": "warning"}


@dataclass(frozen=True)
class FieldSpec:
    key: str
    label: str
    kind: str  # number | int | select | text | bool | classes | shares
    unit: str = ""
    default: Any = None
    options: tuple = ()
    labels: dict = field(default_factory=dict)
    help: str = ""
    optional: bool = False  # number fields: blank allowed (None)
    show_if: dict = field(default_factory=dict)  # other field -> allowed values
    section: str = "Inputs"


@dataclass(frozen=True)
class FacilitySpec:
    key: str  # page / storage facility key, e.g. "multilane"
    chapter: int
    title: str
    input_cls: type
    analyze: Callable
    validate: Callable
    policy_cls: type
    registry: Any  # chapter registry module (get, ERRATA, REFDATA_VERSION)
    fields: tuple[FieldSpec, ...]
    classes: tuple[tuple[str, str], ...] = ()
    presets: dict = field(default_factory=dict)  # key -> (label, fn returning an input)
    option_labels: dict = field(default_factory=dict)  # setting key -> {option: label}
    method_notes: tuple[str, ...] = ()
    step_help: str = ""
    preset_notes: dict = field(default_factory=dict)  # preset key -> note shown when loaded

    @property
    def facility(self) -> str:
        return self.key

    @property
    def sub_type(self) -> str:
        return f"ch{self.chapter}"


SPECS: dict[str, FacilitySpec] = {}


def register(spec: FacilitySpec) -> FacilitySpec:
    SPECS[spec.key] = spec
    return spec


def spec(key: str) -> FacilitySpec:
    if not SPECS:
        from indo_hcm.services import catalog_specs  # noqa: F401  (registers every chapter spec)
    return SPECS[key]


# --------------------------------------------------------------------------- form
def blank_form(sp: FacilitySpec) -> dict[str, Any]:
    form: dict[str, Any] = {"name": "", "location": "", "notes": ""}
    for f in sp.fields:
        if f.kind in ("classes", "shares"):
            form[f.key] = {k: 0 for k, _ in sp.classes}
        else:
            form[f.key] = f.default
    form["site_pcu"] = {}
    return form


def input_to_form(sp: FacilitySpec, inp) -> dict[str, Any]:
    form = blank_form(sp)
    for name, value in dataclasses.asdict(inp).items():
        if name in form and isinstance(form[name], dict) and isinstance(value, dict):
            form[name] = {**form[name], **value}
        else:
            form[name] = value
    return form


def presets(sp: FacilitySpec) -> dict[str, str]:
    return {k: label for k, (label, _) in sp.presets.items()}


def preset_form(sp: FacilitySpec, key: str) -> dict[str, Any]:
    return input_to_form(sp, sp.presets[key][1]())


class FormError(ValueError):
    def __init__(self, problems: list[dict[str, str]]):
        self.problems = problems
        super().__init__("; ".join(p["message"] for p in problems))


def _num(value, label, problems, optional):
    if value is None or value == "":
        return None if optional else 0
    if isinstance(value, bool):
        return value
    try:
        x = float(value)
    except (TypeError, ValueError):
        problems.append({"scope": "form", "field": label, "message": f"{label} must be a number."})
        return None
    if not math.isfinite(x):
        problems.append({"scope": "form", "field": label, "message": f"{label} must be finite."})
        return None
    return int(x) if x == int(x) else x


def build_input(sp: FacilitySpec, form: dict[str, Any]):
    problems: list[dict[str, str]] = []
    known = {f.name for f in fields(sp.input_cls)}
    kw: dict[str, Any] = {}
    for f in sp.fields:
        if f.key not in known:
            continue
        v = form.get(f.key, f.default)
        if f.kind in ("number", "int"):
            kw[f.key] = _num(v, f.label, problems, f.optional)
        elif f.kind in ("classes", "shares"):
            row = {c: _num(n, f"{f.label} {c}", problems, True) for c, n in (v or {}).items()}
            kw[f.key] = {c: n for c, n in row.items() if n}
        elif f.kind == "bool":
            kw[f.key] = bool(v)
        else:
            kw[f.key] = v
    if "site_pcu" in known:
        kw["site_pcu"] = {k: _num(v, f"site PCU {k}", problems, True) for k, v in (form.get("site_pcu") or {}).items()
                          if v not in (None, "")}
    for k in ("name", "location", "notes"):
        if k in known:
            kw[k] = form.get(k) or ("Untitled" if k == "name" else "")
    if problems:
        raise FormError(problems)
    return sp.input_cls(**kw)


# --------------------------------------------------------------------------- settings
def setting_specs(sp: FacilitySpec) -> list[dict[str, Any]]:
    default = sp.policy_cls()
    cls = sp.policy_cls
    return [{"key": k, "setting_id": cls.SETTING_IDS[k], "options": opts,
             "labels": {o: sp.option_labels.get(k, {}).get(o, o) for o in opts},
             "default": getattr(default, k), "description": cls.DESCRIPTIONS[cls.SETTING_IDS[k]]}
            for k, opts in cls.OPTIONS.items()]


def approved_default(sp: FacilitySpec) -> dict[str, Any]:
    return _jsonable(sp.policy_cls().as_dict())


def make_policy(sp: FacilitySpec, values: dict[str, Any] | None):
    values = dict(values or {})
    unknown = set(values) - {f.name for f in fields(sp.policy_cls)}
    if unknown:
        raise ValueError(f"Unknown setting(s): {sorted(unknown)}")
    return sp.policy_cls(**values)


# --------------------------------------------------------------------------- analysis
def _form_issues(err: FormError) -> list[IssueView]:
    return [IssueView("E", "form", p["message"], p["scope"], p["field"]) for p in err.problems]


def check(sp: FacilitySpec, form: dict[str, Any], policy: dict[str, Any] | None = None) -> list[IssueView]:
    try:
        inp = build_input(sp, form)
    except FormError as e:
        return _form_issues(e)
    except TypeError as e:
        return [IssueView("E", "form", f"Form does not match the input: {e}")]
    return [_view(i) for i in sp.validate(inp, make_policy(sp, policy))]


def summarise(result) -> dict[str, Any]:
    return _jsonable({
        "chapter": result.chapter, "facility": result.facility, "los": result.los,
        "primary_measure": result.primary_measure, "primary_value": result.primary_value,
        "headline": [[k, v] for k, v in result.headline.items()], "los_note": result.los_note,
        "tables": [{"title": t.title, "columns": list(t.columns), "rows": [list(r) for r in t.rows], "note": t.note}
                   for t in result.tables],
        "charts": [dataclasses.asdict(c) for c in result.charts],
        "values": result.values, "interpretations": result.interpretations,
        "settings_used": result.trace.settings_used(), "errata_cited": result.errata_cited,
        "refdata_version": result.refdata_version, "method": result.method, "step_count": len(result.trace.steps),
    })


def _record(sp, form, policy, result, title) -> repository.AnalysisRecord:
    steps = tuple(
        repository.StepRow(
            seq=s.seq, step_id=s.step_id, title=s.name, scope=s.scope, equation_id=s.reference,
            equation_latex=s.formula, inputs=[_jsonable(dataclasses.asdict(t)) for t in s.inputs],
            substituted=s.substituted, result=_jsonable(s.result), result_unit=s.unit, source_ref=s.source,
            refdata_ids=s.refdata_ids, settings=_jsonable(list(s.settings)), note="\n".join(s.notes),
            erratum_ids=s.errata, is_final=s.is_final)
        for s in result.trace.steps)
    warnings = tuple(repository.WarningRow(LEVEL[i.severity], i.code, i.message, i.scope, i.field, i.source,
                                           tuple(i.errata)) for i in result.issues)
    notes = tuple(repository.WarningRow("info", f"interpretation:{k}", v) for k, v in result.interpretations.items())
    out = summarise(result)
    return repository.AnalysisRecord(
        facility=sp.facility, sub_type=sp.sub_type, title=title or form.get("name") or "Untitled",
        inputs=_jsonable(form), outputs=out, los=result.los, primary_measure=result.primary_measure,
        primary_value=result.primary_value if isinstance(result.primary_value, (int, float)) else None,
        policy=_jsonable(policy.as_dict()), engine_version=indo_hcm.__version__, data_version=result.refdata_version,
        status="warning" if result.warnings else "ok", steps=steps, warnings=warnings + notes)


def calculate(sp: FacilitySpec, form: dict[str, Any], policy: dict[str, Any] | None = None, save: bool = True,
              title: str | None = None, db_path: str | None = None, project_id: int | None = None,
              parent_id: int | None = None) -> Outcome:
    try:
        inp = build_input(sp, form)
    except FormError as e:
        return Outcome(False, _form_issues(e), error="The form has non-numeric values.")
    pol = make_policy(sp, policy)
    try:
        result = sp.analyze(inp, pol)
    except InputError as e:
        return Outcome(False, [_view(i) for i in e.issues], error="Input errors block the calculation.")
    except CalculationError as e:
        return Outcome(False, [_view(i) for i in sp.validate(inp, pol)] + [_view(e.issue)], error=str(e))
    except ArithmeticError as e:
        return Outcome(False, [IssueView("E", "arithmetic", f"Calculation stopped: {e}.")],
                       error=f"Calculation stopped: {e}.")
    rec = replace(_record(sp, form, pol, result, title), project_id=project_id, parent_id=parent_id)
    outcome = Outcome(True, [_view(i) for i in result.issues], summary=rec.outputs, steps=step_dicts(rec.steps))
    if save:
        with connection(db_path) as conn:
            outcome.analysis_id = repository.save_analysis(conn, rec)
    return outcome


# --------------------------------------------------------------------------- history
def list_saved(sp: FacilitySpec, limit: int = 50, db_path: str | None = None) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        return repository.list_analyses(conn, facility=sp.facility, limit=limit)


def open_saved(sp: FacilitySpec, analysis_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    with connection(db_path) as conn:
        rec = repository.get_analysis(conn, analysis_id)
    if rec is None or rec.facility != sp.facility:
        return None
    return {"id": rec.id, "title": rec.title, "form": rec.inputs, "policy": rec.policy, "outputs": rec.outputs,
            "los": rec.los, "primary_value": rec.primary_value, "status": rec.status,
            "warnings": [w.__dict__ for w in rec.warnings], "steps": step_dicts(rec.steps),
            "engine_version": rec.engine_version, "data_version": rec.data_version, "created_at": rec.created_at}


def delete_saved(sp: FacilitySpec, analysis_id: int, db_path: str | None = None) -> bool:
    if open_saved(sp, analysis_id, db_path) is None:
        return False
    with connection(db_path) as conn:
        return repository.delete_analysis(conn, analysis_id)


# --------------------------------------------------------------------------- trace presentation
LATEX_MARKS = ("\\", "_", "^")


def split_source(cite: str) -> dict[str, str]:
    parts = [p.strip() for p in cite.split(", ")]
    if len(parts) < 4 or not parts[1].startswith("Ch. ") or not parts[-1].startswith("p. "):
        raise ValueError(f"Not a manual citation: {cite!r}")
    section = parts[2][len("Sec. "):] if parts[2].startswith("Sec. ") else ""
    item_parts = parts[3:-1] if section else parts[2:-1]
    return {"document": parts[0], "chapter": parts[1][len("Ch. "):], "section": section,
            "item": ", ".join(item_parts), "page": parts[-1][len("p. "):], "cite": cite}


def erratum_text(sp: FacilitySpec, eid: str) -> dict[str, str]:
    e = sp.registry.ERRATA[eid]
    return {"id": e.id, "title": e.title, "description": e.description, "classification": e.classification,
            "handling": e.software_handling,
            "where": "; ".join(f"{loc.item}, p. {loc.manual_page}" for loc in e.locations)}


def setting_text(sp: FacilitySpec, sid: str, option: str) -> dict[str, str]:
    key, _, value = option.partition("=")
    return {"id": sid, "key": key, "value": value, "description": sp.policy_cls.DESCRIPTIONS[sid]}


def present_step(sp: FacilitySpec, step: dict[str, Any]) -> dict[str, Any]:
    formula = step["equation_latex"]
    return {**step, "category": step["scope"].split(" ", 1)[0],
            "formula_kind": "latex" if any(m in formula for m in LATEX_MARKS) else "text",
            "source": split_source(step["source_ref"]),
            "settings_text": [setting_text(sp, sid, opt) for sid, opt in step["settings"]],
            "errata_text": [erratum_text(sp, e) for e in step["erratum_ids"]],
            "notes": [n for n in step.get("note", "").split("\n") if n]}


def step_ids(steps: list[dict[str, Any]]) -> list[str]:
    def order(x: str):
        head = x.rstrip("0123456789")
        return (head, int(x[len(head):] or 0))
    return sorted({s["step_id"] for s in steps}, key=order)


def present(sp: FacilitySpec, steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    shown = [present_step(sp, s) for s in sorted(steps, key=lambda s: s["seq"])]
    cats: dict[str, dict[str, list]] = {}
    for s in shown:
        cats.setdefault(s["category"], {}).setdefault(s["scope"], []).append(s)
    return [{"key": k, "label": k[0].upper() + k[1:], "step_count": sum(len(v) for v in units.values()),
             "units": [{"scope": sc, "label": sc[0].upper() + sc[1:], "steps": v} for sc, v in units.items()]}
            for k, units in cats.items()]


class Presenter:
    """Adapter with the step_ids/present interface the shared step view expects."""

    def __init__(self, sp: FacilitySpec):
        self.sp = sp

    def step_ids(self, steps):
        return step_ids(steps)

    def present(self, steps):
        return present(self.sp, steps)


def band_table(sp: FacilitySpec, table_id: str) -> dict[str, Any]:
    t = sp.registry.get(table_id)
    return {"id": t.id, "table": t.source.item, "name": t.name, "source": t.source.cite(), "unit": t.unit_of_bands,
            "bands": [{"label": b.label, "printed": b.printed, "lower": b.lower, "upper": b.upper} for b in t.bands]}


def chart_data(sp: FacilitySpec, outputs: dict[str, Any]) -> list[dict[str, Any]]:
    """Stored chart series with their printed band tables. Nothing is recalculated."""
    out = []
    for c in outputs.get("charts", []):
        if not c["values"] or any(v is None for v in c["values"]):
            continue
        out.append({**c, "bands": band_table(sp, c["band_table_id"]) if c["band_table_id"] else None})
    return out
