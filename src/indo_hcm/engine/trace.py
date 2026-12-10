"""Step-by-step calculation trace.

Every number the engine produces is recorded as a Step: which equation or
table, the inputs with units, the substituted expression, the result, the
Indo-HCM source, the interpretation settings used and any erratum cited.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class TraceInput:
    name: str
    value: Any
    unit: str
    origin: str = ""  # "user input", "R6-06a", "step B6", ...


@dataclass(frozen=True)
class Step:
    seq: int
    step_id: str  # checklist step, e.g. "B6"
    name: str
    scope: str  # "intersection", "approach NB", "group NB-T"
    reference: str  # e.g. "Eq 6.2", "Table 6.5"
    formula: str  # printed form (LaTeX where available)
    inputs: tuple[TraceInput, ...]
    substituted: str
    result: Any
    unit: str
    source: str  # SourceRef.cite()
    refdata_ids: tuple[str, ...] = ()
    settings: tuple[tuple[str, str], ...] = ()  # (setting id, option)
    errata: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    is_final: bool = False  # True for results reported as final outputs


@dataclass
class StepTrace:
    steps: list[Step] = field(default_factory=list)

    def add(self, **kwargs) -> Step:
        inputs = tuple(kwargs.pop("inputs", ()))
        step = Step(seq=len(self.steps) + 1, inputs=inputs, **kwargs)
        self.steps.append(step)
        return step

    def for_scope(self, scope: str) -> list[Step]:
        return [s for s in self.steps if s.scope == scope]

    def settings_used(self) -> dict[str, str]:
        out: dict[str, str] = {}
        for s in self.steps:
            for sid, opt in s.settings:
                out[sid] = opt
        return dict(sorted(out.items(), key=lambda kv: _setting_order(kv[0])))

    def errata_cited(self) -> list[str]:
        return sorted({e for s in self.steps for e in s.errata})


def _setting_order(setting_id: str) -> tuple[int, ...]:
    """Numeric order of setting ids: "S2" < "S12" (Chapter 6), "S8-2" < "S8-12" (Chapter 8)."""
    return tuple(int(part) for part in setting_id[1:].split("-"))


def fmt(x: Any) -> str:
    """Format a number for a substituted expression without losing precision."""
    if isinstance(x, float):
        return format(x, ".10g")
    return str(x)
