"""Interpretation settings S1-S12 for Chapter 6 (approved by Nikhil, 2026-12-10).

Each option is a reading of the manual itself; none brings in an outside value.
The option used is recorded on every step it affects.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

OPTIONS: dict[str, tuple[str, ...]] = {
    "volume_basis": ("eq_6_1", "example_convention"),
    "delay_capacity": ("movement_group", "intersection"),
    "effective_green": ("user_input", "G_minus_amber"),
    "lost_time": ("user_input", "cycle_minus_effective_greens"),
    "critical_group": ("max_flow_ratio",),
    "los_boundary": ("worse", "better"),
    "surge_method": ("table_6_5", "annexure_6g"),
    "surge_green": ("displayed_G", "effective_g"),
    "surge_edge": ("upper_band", "lower_band"),
    "fbr_width": ("ge_7", "gt_7"),
    "rt_exclusive_width": ("user_input",),
    "bus_blockage_time": ("default_18s", "land_use_table_6G1", "user_value"),
    "cycle_check": ("warn",),
}

SETTING_IDS: dict[str, str] = {
    "volume_basis": "S1",
    "delay_capacity": "S2",
    "effective_green": "S3",
    "lost_time": "S4",
    "critical_group": "S5",
    "los_boundary": "S6",
    "surge_method": "S7",
    "surge_green": "S8",
    "surge_edge": "S8",
    "fbr_width": "S9",
    "rt_exclusive_width": "S10",
    "bus_blockage_time": "S11",
    "cycle_check": "S12",
}

DESCRIPTIONS: dict[str, str] = {
    "S1": "Volume entering X, delay and the Eq. 6.15/6.16 weights. eq_6_1: v = V/PHF. "
          "example_convention: V x PHF, used only to reproduce Example 6.10.1 (E6-01).",
    "S2": "Capacity used as cSI in Eq. 6.11-6.13. movement_group (reproduces both examples) or "
          "intersection (as the legend defines it, E6-02).",
    "S3": "Effective green g: user input (UI pre-fills G - amber) or computed as G - amber.",
    "S4": "Total lost time L for Eq. 6.8: user input, or C minus the sum of effective greens of the "
          "critical groups.",
    "S5": "Critical movement group of each phase: highest v/SF.",
    "S6": "Value on an unsigned Table 6.7/6.8 boundary or in a Table 6.8 gap: worse or better LOS. "
          "Printed < and > signs are always respected.",
    "S7": "Initial surge factor from Table 6.5 or from Annexure 6G equations.",
    "S8": "Green time that selects the Table 6.5 row (displayed G or effective g) and the band "
          "used at an exact shared edge.",
    "S9": "fbr applies for w >= 7 m (main text) or w > 7 m (Annexure 6G) (E6-10).",
    "S10": "Width of an exclusive right-turn group: always user input; 3 m (Annexure 6G) is a hint only.",
    "S11": "Bus blockage time tb: 18 s, Table 6G.1 land-use value, or a user value.",
    "S12": "Cycle length is an input; warn if it differs from the sum of phase intervals (E6-05).",
}


@dataclass(frozen=True)
class Chapter6Policy:
    volume_basis: str = "eq_6_1"
    delay_capacity: str = "movement_group"
    effective_green: str = "user_input"
    lost_time: str = "user_input"
    critical_group: str = "max_flow_ratio"
    los_boundary: str = "worse"
    surge_method: str = "table_6_5"
    surge_green: str = "displayed_G"
    surge_edge: str = "upper_band"
    fbr_width: str = "ge_7"
    rt_exclusive_width: str = "user_input"
    bus_blockage_time: str = "default_18s"
    cycle_check: str = "warn"

    def __post_init__(self) -> None:
        for f in fields(self):
            value = getattr(self, f.name)
            if value not in OPTIONS[f.name]:
                raise ValueError(f"{SETTING_IDS[f.name]} {f.name}: {value!r} not one of {OPTIONS[f.name]}")

    def tag(self, name: str) -> tuple[str, str]:
        return (SETTING_IDS[name], f"{name}={getattr(self, name)}")

    def changed_from_default(self) -> dict[str, str]:
        default = Chapter6Policy()
        return {f.name: getattr(self, f.name) for f in fields(self)
                if getattr(self, f.name) != getattr(default, f.name)}

    def as_dict(self) -> dict[str, str]:
        return {f.name: getattr(self, f.name) for f in fields(self)}


APPROVED_DEFAULT = Chapter6Policy()
