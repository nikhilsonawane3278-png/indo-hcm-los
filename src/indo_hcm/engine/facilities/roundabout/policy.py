"""Interpretation settings S7-1 to S7-3 for Chapter 7 (decided under Nikhil's delegation of 2026-12-10;
decision log docs/DECISIONS_ch07.md)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from indo_hcm.engine.common.settings import SettingsBase


@dataclass(frozen=True)
class Chapter7Policy(SettingsBase):
    capacity_model: str = "table_7_6"
    vc_rule: str = "any_entry"
    los_boundary: str = "worse"

    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        "capacity_model": ("table_7_6", "eq_from_table_7_6", "eq_from_table_7_5"), "vc_rule": ("any_entry",),
        "los_boundary": ("worse", "better")}
    SETTING_IDS: ClassVar[dict[str, str]] = {"capacity_model": "S7-1", "vc_rule": "S7-2", "los_boundary": "S7-3"}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "S7-1": "Entry capacity model: Table 7.6 A and B as printed (default), Eq 7.1-7.3 with the Table 7.6 critical "
                "gap and follow-up time (unrounded A, B), or Eq 7.1-7.3 with Table 7.5. Field-measured critical gaps "
                "are an input and override all three (E7-01, E7-02).",
        "S7-2": "LOS F when any entry has v/c (Qe / C, PCU/h) above 1.0, regardless of delay (Sec. 7.7, E7-05).",
        "S7-3": "Delay in a gap of Table 7.7 (5-6, 15-16 s ...): worse LOS (default) or better LOS (E7-03).",
    }


APPROVED_DEFAULT = Chapter7Policy()
