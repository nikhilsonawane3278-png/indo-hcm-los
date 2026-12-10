"""Interpretation settings S10-1 to S10-6 for Chapter 10 (decided under Nikhil's delegation of 2026-12-10;
decision log docs/DECISIONS_ch10.md)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from indo_hcm.engine.common.settings import SettingsBase


@dataclass(frozen=True)
class Chapter10Policy(SettingsBase):
    pt_definition: str = "by_table"
    pti_basis: str = "eq_10_5"
    sd: str = "sample"
    percentile: str = "linear"
    measures: str = "recommended"
    los_boundary: str = "worse"

    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        "pt_definition": ("by_table", "t95", "t90_t10"), "pti_basis": ("eq_10_5", "example_10_17_2"),
        "sd": ("sample", "population"), "percentile": ("linear", "nearest_rank"),
        "measures": ("recommended", "all"), "los_boundary": ("worse", "better")}
    SETTING_IDS: ClassVar[dict[str, str]] = {"pt_definition": "S10-1", "pti_basis": "S10-2", "sd": "S10-3",
                                             "percentile": "S10-4", "measures": "S10-5", "los_boundary": "S10-6"}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "S10-1": "Planning time PT: by table (default: 95th percentile for Table 10.2, as Sec. 10.3 and 10.9; "
                 "T90 - T10 for Tables 10.5-10.7, whose PT/km lies below the average time/km), 95th percentile "
                 "everywhere, or T90 - T10 everywhere (Example 10.17.2) (E10-01).",
        "S10-2": "PTI: Eq 10.5, 95th percentile / free-flow time on the same basis (default), or the Example "
                 "10.17.2 ratio of the per-km 95th percentile to the segment free-flow time (E10-02).",
        "S10-3": "Standard deviation for CV: sample (n - 1, default) or population (n) (E10-09).",
        "S10-4": "Percentiles from samples: linear interpolation at position (n - 1)p (default, reproduces Example "
                 "10.17.2) or nearest rank (E10-09).",
        "S10-5": "Measures that set the LOS: recommended (PT and PTI for private vehicles, Sec. 10.11; every "
                 "measure of Tables 10.1, 10.4-10.7) or all measures; the worse LOS governs (E10-10).",
        "S10-6": "Value on a shared edge, overlap or gap of Tables 10.1-10.7: worse LOS (default) or better LOS.",
    }


APPROVED_DEFAULT = Chapter10Policy()
