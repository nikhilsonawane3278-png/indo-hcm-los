"""Interpretation settings S2-1 to S2-6 for Chapter 2 (decided under Nikhil's delegation of 2026-12-10;
decision log docs/DECISIONS_ch02.md)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar

from indo_hcm.engine.common.settings import SettingsBase


@dataclass(frozen=True)
class Chapter2Policy(SettingsBase):
    flow_method: str = "pcu_interpolated"
    composition_outside_range: str = "limit"
    factor_combination: str = "multiplicative"
    factor_interpolation: str = "linear"
    nfpc_capacity: str = "adjusted"
    los_boundary: str = "worse"

    OPTIONS: ClassVar[dict[str, tuple[str, ...]]] = {
        "flow_method": ("pcu_interpolated", "pcu_median", "se"), "composition_outside_range": ("limit",),
        "factor_combination": ("multiplicative",), "factor_interpolation": ("linear", "lower_point"),
        "nfpc_capacity": ("adjusted", "base"), "los_boundary": ("worse", "better")}
    SETTING_IDS: ClassVar[dict[str, str]] = {
        "flow_method": "S2-1", "composition_outside_range": "S2-2", "factor_combination": "S2-3",
        "factor_interpolation": "S2-4", "nfpc_capacity": "S2-5", "los_boundary": "S2-6"}
    DESCRIPTIONS: ClassVar[dict[str, str]] = {
        "S2-1": "Conversion of veh/h to PCU/h: Table 2.4 PCU interpolated by composition over the Table 2.5 range "
                "(Eq 2.24, Example 2.12.1, default), Table 2.4 medians, or the stream equivalency factor (Eq 2.6/2.7).",
        "S2-2": "Composition outside the Table 2.5 range: the limiting PCU (Example 2.12.1 note, E2-06).",
        "S2-3": "Adjusted capacity = base capacity x fw x fps x fds; roughness and hill equations replace the base "
                "capacity and fps is not applied to Eq 2.17/2.18 (E2-03).",
        "S2-4": "Factor between tabulated points (Tables 2.6-2.8): linear interpolation (default) or the next lower "
                "tabulated point; outside the table the calculation stops (E2-04).",
        "S2-5": "Capacity in NFPC: adjusted (default) or base capacity (E2-08).",
        "S2-6": "NFPC or v/c on a shared edge or in a gap between LOS bands: worse LOS (default) or better LOS "
                "(E2-07).",
    }


APPROVED_DEFAULT = Chapter2Policy()
