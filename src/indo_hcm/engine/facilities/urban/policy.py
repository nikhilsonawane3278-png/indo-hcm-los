"""Interpretation settings S5-1 to S5-5 for Chapter 5 (decided under Nikhil's delegation of 2026-12-10;
decision log docs/DECISIONS_ch05.md)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from indo_hcm.engine.common.settings import SettingsBase


@dataclass(frozen=True)
class Chapter5Policy(SettingsBase):
    flow_method: str = "pcu"
    pcu_table: str = "by_analysis"
    missing_pcu: str = "table_5_2"
    los_boundary: str = "worse"
    los_measure: str = "vc"

    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        "flow_method": ("pcu", "se"), "pcu_table": ("by_analysis", "table_5_2"),
        "missing_pcu": ("table_5_2", "error"), "los_boundary": ("worse", "better"),
        "los_measure": ("vc", "ffs", "worse_of")}
    SETTING_IDS: ClassVar[dict[str, str]] = {
        "flow_method": "S5-1", "pcu_table": "S5-2", "missing_pcu": "S5-3", "los_boundary": "S5-4",
        "los_measure": "S5-5"}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "S5-1": "Conversion of veh/h to PCU/h: median PCU values (Method 1, default, as all four examples) or the "
                "stream equivalency factor (Eq. 5.2/5.3, Method 2).",
        "S5-2": "PCU table: Table 5.3 for the road width when evaluating an existing road and Table 5.2 when "
                "planning (Sec. 5.4.2, default), or Table 5.2 always.",
        "S5-3": "Vehicle type with no median ('-') in the chosen table: Table 5.2 median of the same road group with "
                "a warning (default) or stop (E5-06, E5-07).",
        "S5-4": "A v/c or % of FFS between two printed LOS bands: worse LOS (default) or better LOS (E5-03).",
        "S5-5": "LOS measure: v/c (default, as the examples), percentage of free-flow speed (needs stream speed and "
                "FFS), or the worse of the two (E5-13).",
    }


APPROVED_DEFAULT = Chapter5Policy()
