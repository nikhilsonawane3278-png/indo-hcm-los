"""Interpretation settings S4-1 to S4-7 for Chapter 4 (decided under Nikhil's delegation of 2026-12-10;
decision log docs/DECISIONS_ch04.md)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from indo_hcm.engine.common.settings import SettingsBase


@dataclass(frozen=True)
class Chapter4Policy(SettingsBase):
    flow_method: str = "se"
    pcu_values: str = "median"
    grade_capacity: str = "table_4_6_else_text"
    los_boundary: str = "worse"
    los_measure: str = "density"
    other_width_vc_table: str = "by_location"
    los_f: str = "above_last_band"

    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        "flow_method": ("se", "pcu"), "pcu_values": ("median", "vc_rule"),
        "grade_capacity": ("table_4_6_else_text",), "los_boundary": ("worse", "better"),
        "los_measure": ("density", "vc"), "other_width_vc_table": ("by_location",), "los_f": ("above_last_band",)}
    SETTING_IDS: ClassVar[dict[str, str]] = {
        "flow_method": "S4-1", "pcu_values": "S4-2", "grade_capacity": "S4-3", "los_boundary": "S4-4",
        "los_measure": "S4-5", "other_width_vc_table": "S4-6", "los_f": "S4-7"}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "S4-1": "Conversion of veh/h to PCU/h: stream equivalency factor (Eq. 4.8-4.11, Method 1, default) or "
                "Table 4.4 PCU values (Method 2).",
        "S4-2": "PCU value from the Table 4.4 range: median (as Example 4.9.1, default) or one pass of the Sec. "
                "4.5.3.1 v/c rule (upper limit below v/c 0.3, median 0.3-0.7, lower limit 0.7-0.9) using the v/c "
                "obtained with medians (E4-06).",
        "S4-3": "Grade: Table 4.6 capacities for six-lane interurban sections; the Sec. 4.5.2.2 percentages (30 % up, "
                "3 % down) for other carriageways, with a warning (E4-03, E4-14).",
        "S4-4": "A density or v/c between two printed LOS bands: worse LOS (default) or better LOS (E4-01).",
        "S4-5": "LOS measure: density (Sec. 4.7, default) or v/c. Carriageways not in Tables 4.7-4.9 always use v/c "
                "(Sec. 4.7).",
        "S4-6": "v/c bands for carriageways not in Tables 4.7-4.9: Table 4.8 for interurban, Table 4.9 for urban "
                "(D4-4, E4-07).",
        "S4-7": "LOS F (not printed in Tables 4.7-4.9): v/c above 1.00 or density above the printed E row, from "
                "Annexure 4F (E4-02).",
    }


APPROVED_DEFAULT = Chapter4Policy()
