"""Result containers. Values are unrounded; rounding is for display only."""

from __future__ import annotations

from dataclasses import dataclass, field

from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.engine.trace import StepTrace
from indo_hcm.engine.validation import Issue


@dataclass(frozen=True)
class GroupResult:
    approach_id: str
    group_id: str
    movements: tuple[str, ...]
    phases: tuple[str, ...]
    v: float
    w: float
    usf0: float
    fbb: float
    fbr: float
    fis: float
    sf: float
    g: float
    g_over_c: float
    capacity: float
    x: float
    flow_ratio: float
    d1: float
    d1_adjusted: float  # 0.9 d1, the first term of Eq. 6.9
    d2: float
    d3: float
    t: float
    u: float
    delay: float
    los_delay: str
    los_vc_guide: str


@dataclass(frozen=True)
class ApproachResult:
    approach_id: str
    volume: float
    delay: float
    los: str


@dataclass(frozen=True)
class IntersectionResult:
    volume: float
    delay: float
    los: str
    critical_vc: float | None
    critical_vc_note: str
    critical_groups: tuple[str, ...]
    lost_time: float | None
    lost_time_method: str


@dataclass
class SignalizedResult:
    groups: list[GroupResult]
    approaches: list[ApproachResult]
    intersection: IntersectionResult
    trace: StepTrace
    issues: list[Issue]
    policy: Chapter6Policy
    refdata_version: str
    method: str = "Indo-HCM 2017, Chapter 6 (Signalized Intersections) only"
    interpretations: dict[str, str] = field(default_factory=dict)
    errata_cited: list[str] = field(default_factory=list)

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "W"]
