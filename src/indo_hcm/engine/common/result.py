"""Uniform result contract for the chapters built after Chapter 8 (2-5, 7, 9, 10).

Each chapter engine returns a FacilityResult: the headline measure and LOS, display tables, chart
series and the full StepTrace. Values are unrounded; services and reports only format them.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from indo_hcm.engine.trace import StepTrace
from indo_hcm.engine.validation import Issue


@dataclass(frozen=True)
class ResultTable:
    title: str
    columns: tuple[str, ...]
    rows: tuple[tuple[Any, ...], ...]
    note: str = ""


@dataclass(frozen=True)
class ChartSeries:
    """One chart: bars or points against a band table (bands as printed; nothing recalculated)."""

    key: str
    title: str
    x_label: str
    y_label: str
    labels: tuple[str, ...]
    values: tuple[float, ...]
    band_table_id: str = ""
    caption: str = ""
    second_values: tuple[float, ...] = ()  # optional comparison series on the same axis (same unit)
    second_name: str = ""
    first_name: str = ""


@dataclass
class FacilityResult:
    chapter: int
    facility: str
    los: str | None
    primary_measure: str
    primary_value: float | None
    headline: dict[str, Any]  # label -> value (unrounded) shown on the result card
    tables: list[ResultTable]
    trace: StepTrace
    issues: list[Issue]
    policy: Any
    refdata_version: str
    method: str
    los_note: str = ""
    charts: list[ChartSeries] = field(default_factory=list)
    interpretations: dict[str, str] = field(default_factory=dict)
    values: dict[str, Any] = field(default_factory=dict)  # machine-readable results for tests

    @property
    def warnings(self) -> list[Issue]:
        return [i for i in self.issues if i.severity == "W"]

    @property
    def errata_cited(self) -> list[str]:
        cited = set(self.trace.errata_cited()) | {e for i in self.issues for e in i.errata}
        return sorted(cited, key=lambda x: (x.split("-")[0], int(x.split("-")[1])))
