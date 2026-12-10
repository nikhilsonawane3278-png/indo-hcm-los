"""Interpretation settings S9-1 to S9-4 for Chapter 9 (decided under Nikhil's delegation of 2026-12-10;
decision log docs/DECISIONS_ch09.md)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from indo_hcm.engine.common.settings import SettingsBase


@dataclass(frozen=True)
class Chapter9Policy(SettingsBase):
    shy_degree: str = "middle"
    los_boundary: str = "worse"
    stair_fob_measure: str = "flow"
    growth: str = "compound"

    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        "shy_degree": ("middle", "low", "high"), "los_boundary": ("worse", "better"),
        "stair_fob_measure": ("flow", "worse_of"), "growth": ("compound",)}
    SETTING_IDS: ClassVar[dict[str, str]] = {"shy_degree": "S9-1", "los_boundary": "S9-2",
                                             "stair_fob_measure": "S9-3", "growth": "S9-4"}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "S9-1": "Shy distance from Table 9.7: middle of the two printed values (default, the manual's rule when the "
                "degree of obstruction is not known), lower value (moderate) or higher value (high obstruction).",
        "S9-2": "Value on a shared edge, overlap or gap of Tables 9.10-9.13: worse LOS (default) or better LOS "
                "(E9-03, E9-04, E9-05).",
        "S9-3": "Stairway and FOB PLOS: flow governs (default, Figures 9.15/9.16) or the worse of flow, speed and "
                "space when speed is given (E9-09).",
        "S9-4": "Growth of the peak count: count x (1 + r)^n (E9-10).",
    }


APPROVED_DEFAULT = Chapter9Policy()
