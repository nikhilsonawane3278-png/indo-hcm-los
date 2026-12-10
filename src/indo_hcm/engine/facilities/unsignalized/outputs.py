"""Chapter 8 result containers. Values are unrounded; rounding is for display only."""

from __future__ import annotations

from dataclasses import dataclass, field

from indo_hcm.engine.facilities.unsignalized.policy import Chapter8Policy
from indo_hcm.engine.trace import StepTrace
from indo_hcm.engine.validation import Issue


@dataclass(frozen=True)
class MovementResult:
    movement: int
    rank: str
    analysis_row: str  # RT_FROM_MAJOR / RT_FROM_MINOR / THROUGH_ON_MINOR
    status: str  # "computed" or "not computed"
    v: float  # subject movement flow, PCU/h
    vc: float | None
    vc_reference: str  # e.g. "Eq 8.1", "Eq 8.1 + v6 (Sec. 8.5.3, p. 8-9)", "Eq 8.11"
    conflicting_movements: tuple[int, ...]
    plv: float | None
    tc_base: float | None
    flv: float | None
    tc: float | None
    tc_source: str  # "Eq 8.13" or "site-specific (Annexure 8A)"
    tf: float | None
    a: float | None
    b: float | None
    capacity: float | None
    vc_ratio: float | None
    los: str | None
    note: str = ""


@dataclass
class UnsignalizedResult:
    movements: list[MovementResult]
    flows: dict[int, float]  # all movements, PCU/h
    trace: StepTrace
    issues: list[Issue]
    policy: Chapter8Policy
    refdata_version: str
    method: str = "Indo-HCM 2017, Chapter 8 (Unsignalized Intersections) only"
    intersection_los_note: str = ("Chapter 8 gives LOS for each analysed movement only (Sec. 8.5.6); no "
                                  "intersection LOS is reported.")
    interpretations: dict[str, str] = field(default_factory=dict)
    errata_cited: list[str] = field(default_factory=list)

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "W"]

    def movement(self, number: int) -> MovementResult:
        return next(m for m in self.movements if m.movement == number)
