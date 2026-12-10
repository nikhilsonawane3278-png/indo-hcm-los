"""Interpretation settings S1-S12 for Chapter 6: metadata for the settings panel, policy building,
and named policies saved in SQLite."""

from __future__ import annotations

from dataclasses import dataclass, fields

from indo_hcm.engine.policy import APPROVED_DEFAULT, DESCRIPTIONS, OPTIONS, SETTING_IDS, Chapter6Policy
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection

FACILITY = "signalized"

# Plain-language option labels shown in the panel. The stored value is the option key itself.
OPTION_LABELS: dict[str, dict[str, str]] = {
    "volume_basis": {"eq_6_1": "Eq. 6.1: v = V / PHF",
                     "example_convention": "V x PHF (reproduces Example 6.10.1 only; validation use)"},
    "delay_capacity": {"movement_group": "Movement-group capacity c",
                       "intersection": "Intersection capacity cSI (comparison only)"},
    "effective_green": {"user_input": "User input (form pre-fills G - amber)",
                        "G_minus_amber": "Always computed as G - amber"},
    "lost_time": {"user_input": "User input L",
                  "cycle_minus_effective_greens": "Calculated: C - sum of effective greens of critical groups"},
    "critical_group": {"max_flow_ratio": "Highest v/SF in each phase"},
    "los_boundary": {"worse": "Worse LOS (disclosed in results)", "better": "Better LOS"},
    "surge_method": {"table_6_5": "Table 6.5", "annexure_6g": "Annexure 6G equations (6G.5, 6G.6)"},
    "surge_green": {"displayed_G": "Displayed green G selects the Table 6.5 row",
                    "effective_g": "Effective green g selects the row"},
    "surge_edge": {"upper_band": "Upper band at an exact shared edge", "lower_band": "Lower band at the edge"},
    "fbr_width": {"ge_7": "fbr applies for w >= 7 m (main text)", "gt_7": "fbr applies for w > 7 m (Annexure 6G)"},
    "rt_exclusive_width": {"user_input": "User input (3 m from Annexure 6G is a hint only)"},
    "bus_blockage_time": {"default_18s": "tb = 18 s (Sec. 6.6.1)",
                          "land_use_table_6G1": "tb from Table 6G.1 by land use",
                          "user_value": "User value of tb"},
    "cycle_check": {"warn": "Use C as entered; warn if it differs from the sum of phase intervals"},
}


@dataclass(frozen=True)
class SettingSpec:
    key: str  # Chapter6Policy field
    setting_id: str  # S1..S12
    options: tuple[str, ...]
    labels: dict[str, str]
    default: str  # approved default
    description: str


def setting_specs() -> list[SettingSpec]:
    return [SettingSpec(f.name, SETTING_IDS[f.name], OPTIONS[f.name], OPTION_LABELS[f.name],
                        getattr(APPROVED_DEFAULT, f.name), DESCRIPTIONS[SETTING_IDS[f.name]])
            for f in fields(Chapter6Policy)]


def approved_default() -> dict[str, str]:
    return APPROVED_DEFAULT.as_dict()


def make_policy(values: dict[str, str] | None) -> Chapter6Policy:
    """Policy from plain values; missing keys take the approved default. Unknown keys or options raise."""
    values = dict(values or {})
    unknown = set(values) - set(OPTIONS)
    if unknown:
        raise ValueError(f"Unknown setting(s): {sorted(unknown)}")
    return Chapter6Policy(**values)


def changed_from_default(values: dict[str, str]) -> dict[str, str]:
    """{'S1 volume_basis': 'example_convention', ...} for every setting that differs from the approved default."""
    return {f"{SETTING_IDS[k]} {k}": v for k, v in make_policy(values).changed_from_default().items()}


def save_named_policy(name: str, values: dict[str, str], is_default: bool = False, db_path: str | None = None) -> int:
    policy = make_policy(values).as_dict()
    with connection(db_path) as conn:
        return repository.save_policy(conn, FACILITY, name, policy, is_default)


def list_named_policies(db_path: str | None = None) -> list[dict]:
    with connection(db_path) as conn:
        return repository.list_policies(conn, FACILITY)
