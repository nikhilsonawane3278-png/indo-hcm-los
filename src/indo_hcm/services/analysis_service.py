"""Run a Chapter 6 analysis end to end: validate, calculate, save (Architecture doc, Section 4.4).

check()     -> every E/W issue for the form, without calculating (used for inline messages).
calculate() -> validate, run the engine, and (by default) save analysis, steps and warnings
               in one SQLite transaction. Returns plain data only.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, replace
from typing import Any

import indo_hcm
from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.facilities.signalized.inputs import validate
from indo_hcm.engine.validation import CalculationError, InputError, Issue
from indo_hcm.refdata.registry import REFDATA_VERSION
from indo_hcm.services.settings_service import FACILITY, make_policy
from indo_hcm.services.signalized_form import FormError, build_input
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection

SUB_TYPE = "ch6"
PRIMARY_MEASURE = "Intersection control delay dI (s/PCU), Eq. 6.16"
LEVEL = {"E": "error", "W": "warning"}


@dataclass(frozen=True)
class IssueView:
    """An E (error, blocks the calculation) or W (warning) message, as plain data for the app."""
    severity: str
    code: str
    message: str
    scope: str = "intersection"
    field: str = ""
    source: str = ""
    errata: tuple[str, ...] = ()


@dataclass
class Outcome:
    ok: bool
    issues: list[IssueView]
    summary: dict[str, Any] | None = None  # outputs (unrounded) when ok
    analysis_id: int | None = None  # set when saved
    steps: list[dict[str, Any]] = field(default_factory=list)  # the trace as saved (or as it would be saved)
    error: str = ""  # why no result: input errors or a calculation stop (E6-18)

    @property
    def errors(self) -> list[IssueView]:
        return [i for i in self.issues if i.severity == "E"]

    @property
    def warnings(self) -> list[IssueView]:
        return [i for i in self.issues if i.severity == "W"]


def _view(i: Issue) -> IssueView:
    return IssueView(i.severity, i.code, i.message, i.scope, i.field, i.source, tuple(i.errata))


def _form_issues(err: FormError) -> list[IssueView]:
    return [IssueView("E", "form", p["message"], p["scope"], p["field"]) for p in err.problems]


def check(form: dict[str, Any], policy: dict[str, str] | None = None) -> list[IssueView]:
    """Every validation issue for the form under the given settings (Sec. 3 of the checklist)."""
    try:
        inp = build_input(form)
    except FormError as e:
        return _form_issues(e)
    return [_view(i) for i in validate(inp, make_policy(policy))]


def _jsonable(x: Any) -> Any:
    if isinstance(x, tuple | list):
        return [_jsonable(v) for v in x]
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if x is None or isinstance(x, bool | int | float | str):
        return x
    raise TypeError(f"Cannot store value of type {type(x).__name__}")


def summarise(result) -> dict[str, Any]:
    """Outputs for display and analyses.outputs_json. Values are unrounded."""
    return _jsonable({
        "intersection": asdict(result.intersection),
        "approaches": [asdict(a) for a in result.approaches],
        "groups": [asdict(g) for g in result.groups],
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
    notes = tuple(repository.WarningRow("info", f"interpretation:{k}", v)
                  for k, v in result.interpretations.items())
    return repository.AnalysisRecord(
        facility=FACILITY, sub_type=SUB_TYPE, title=title or form.get("name") or "Untitled", inputs=form,
        outputs=summarise(result), los=result.intersection.los, primary_measure=PRIMARY_MEASURE,
        primary_value=result.intersection.delay, policy=policy.as_dict(), engine_version=indo_hcm.__version__,
        data_version=REFDATA_VERSION, status="warning" if result.warnings else "ok", steps=steps,
        warnings=warnings + notes)


def step_dicts(steps) -> list[dict[str, Any]]:
    """Plain JSON-shaped step records (the same shape history_service returns from SQLite)."""
    return [json.loads(json.dumps(asdict(s))) for s in steps]


def calculate(form: dict[str, Any], policy: dict[str, str] | None = None, save: bool = True,
              title: str | None = None, db_path: str | None = None, project_id: int | None = None,
              parent_id: int | None = None) -> Outcome:
    try:
        inp = build_input(form)
    except FormError as e:
        return Outcome(False, _form_issues(e), error="The form has blank or non-numeric required values.")
    pol = make_policy(policy)
    try:
        result = analyze(inp, pol)
    except InputError as e:
        return Outcome(False, [_view(i) for i in e.issues], error="Input errors block the calculation.")
    except CalculationError as e:
        issues = [_view(i) for i in validate(inp, pol)] + [_view(e.issue)]
        return Outcome(False, issues, error=str(e))
    except ArithmeticError as e:  # not expected after validation: report it, never show a number
        return Outcome(False, [IssueView("E", "arithmetic", f"Calculation stopped: {e}.")],
                       error=f"Calculation stopped: {e}.")
    rec = replace(_record(form, pol, result, title), project_id=project_id, parent_id=parent_id)
    outcome = Outcome(True, [_view(i) for i in result.issues], summary=rec.outputs,
                      steps=step_dicts(rec.steps))
    if save:
        with connection(db_path) as conn:
            outcome.analysis_id = repository.save_analysis(conn, rec)
    return outcome


__all__ = ["IssueView", "Outcome", "check", "calculate", "summarise"]
