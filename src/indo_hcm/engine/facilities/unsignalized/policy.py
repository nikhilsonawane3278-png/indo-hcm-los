"""Interpretation settings S8-1 to S8-14 for Chapter 8 (approved by Nikhil, 2026-12-10).

S8-9 default changed from "unweighted" to "weighted" in Step D (decision D8-2,
under the authority Nikhil delegated on 2026-12-10): the two worked examples
disagree (E8-27), and the weighted count is the one consistent with Eq. 8.5/8.6.

Chapter 8 only: nothing here is shared with the Chapter 6 settings (S1-S12),
even where the question is similar (S8-12 is not Chapter 6's S6).

Each option is a reading of the Chapter 8 text itself; none brings in an
outside value. The option used is recorded on every step it affects.
"""

from __future__ import annotations

from dataclasses import dataclass, fields

# S8-2 approved default: Table 8.1 classes "larger than big cars" (R8-18), by input class key.
DEFAULT_LARGE_VEHICLE_CLASSES = ("LCV", "BUS", "TAT", "MAT", "TRAC", "TRAC_TRAILER", "ADV")

OPTIONS: dict[str, tuple[str, ...]] = {
    "plv_units": ("percent", "proportion"),
    "large_vehicle_set": ("default", "user_selected"),
    "gap_column": ("SC", "TW", "AUTO", "BC", "LCV", "BUS", "TAT_MAT"),
    "flv_values": ("table_8_7",),
    "plv_basis": ("vehicles", "pcu"),
    "blank_cell": ("error",),
    "non_base": ("warn", "block"),
    "left_turn_rule": ("text_pp_8_9_8_11", "as_printed"),
    "plv_weights": ("weighted", "unweighted"),
    "tw_pcu": ("by_movement",),
    "heavy_class": ("table_8_3_only",),
    "los_boundary": ("worse", "better"),
    "lane_specific": ("not_applied",),
    "rank_impedance": ("not_applied",),
}

SETTING_IDS: dict[str, str] = {
    "plv_units": "S8-1",
    "large_vehicle_set": "S8-2",
    "gap_column": "S8-3",
    "flv_values": "S8-4",
    "plv_basis": "S8-5",
    "blank_cell": "S8-6",
    "non_base": "S8-7",
    "left_turn_rule": "S8-8",
    "plv_weights": "S8-9",
    "tw_pcu": "S8-10",
    "heavy_class": "S8-11",
    "los_boundary": "S8-12",
    "lane_specific": "S8-13",
    "rank_impedance": "S8-14",
}

DESCRIPTIONS: dict[str, str] = {
    "S8-1": "Unit of PLV in Eq. 8.13. percent (as in both worked examples, disclosed) or proportion "
            "(as the legend words it; diagnostic only, gives tc below the base value) (E8-06).",
    "S8-2": "Classes counted as large vehicles ('larger than big cars'). default: LCV, Bus, 2/3-axle HCV, "
            "multi-axle HCV, tractor, tractor with trailer, animal drawn vehicle; or a user-selected set.",
    "S8-3": "Vehicle column of Tables 8.6 and 8.7. SC (standard car, Eq. 8.14 legend and both examples) or a "
            "user-selected column, labelled non-default (E8-25).",
    "S8-4": "fLV values: Table 8.7 as printed. The examples' 0.457/0.885/0.583 are used only in validation tests "
            "(E8-05).",
    "S8-5": "PLV counted in vehicles (as the examples) or in PCU.",
    "S8-6": "A blank ('-') cell in Tables 8.6/8.7 for the chosen column is an error; never filled (E8-22).",
    "S8-7": "Non-base intersection (Sec. 8.3): compute with a warning listing the failed conditions, or block. "
            "No adjustment factor is invented (E8-21).",
    "S8-8": "Major left turns in the conflicting flow. text_pp_8_9_8_11: two-lane undivided always as printed; "
            "four-lane divided as printed when the left turn is channelized or flared (default), otherwise "
            "Vc1 = v5 + v6, Vc4 = v2 + v3 (p. 8-9) and Eq. 8.11/8.12 for movements 8/11 (p. 8-11); rank 3 as "
            "printed. as_printed: Eq. 8.1-8.12 as printed whatever the channelization (E8-26).",
    "S8-9": "Conflicting streams counted in PLV: every movement in the movement's Vc equation, weighted by the "
            "equation coefficients (default since Step D: reproduces Example 8.6.2 and counts only the half of v2/v5 "
            "that Eq. 8.5/8.6 treat as conflicting) or unweighted (reproduces Example 8.6.1) (E8-27).",
    "S8-10": "Two-wheeler PCU: 0.48 for through movements on major (2, 5), 0.34 for all others (Table 8.3).",
    "S8-11": "Only Table 8.3 classes are accepted; the examples' 'All Heavy Vehicles' 2.34 is not offered (E8-04).",
    "S8-12": "v/c in a Table 8.9 gap (0.15-0.16, 0.35-0.36, 0.55-0.56, 0.80-0.81) or on an unsigned edge: worse or "
             "better LOS. Printed < and > signs are always respected (E8-17).",
    "S8-13": "Lane-specific conflicting flow (Sec. 8.5.3 text) is not applied: no lane split is given (E8-23).",
    "S8-14": "No impedance between ranks: Chapter 8 gives none.",
}


@dataclass(frozen=True)
class Chapter8Policy:
    plv_units: str = "percent"
    large_vehicle_set: str = "default"
    gap_column: str = "SC"
    flv_values: str = "table_8_7"
    plv_basis: str = "vehicles"
    blank_cell: str = "error"
    non_base: str = "warn"
    left_turn_rule: str = "text_pp_8_9_8_11"
    plv_weights: str = "weighted"
    tw_pcu: str = "by_movement"
    heavy_class: str = "table_8_3_only"
    los_boundary: str = "worse"
    lane_specific: str = "not_applied"
    rank_impedance: str = "not_applied"
    large_vehicle_classes: tuple[str, ...] = ()  # used only when large_vehicle_set == "user_selected"

    def __post_init__(self) -> None:
        for name, allowed in OPTIONS.items():
            value = getattr(self, name)
            if value not in allowed:
                raise ValueError(f"{SETTING_IDS[name]} {name}: {value!r} not one of {allowed}")
        if self.large_vehicle_set == "default" and self.large_vehicle_classes:
            raise ValueError("S8-2: large_vehicle_classes is only used with large_vehicle_set='user_selected'")
        if self.large_vehicle_set == "user_selected" and not self.large_vehicle_classes:
            raise ValueError("S8-2: user_selected needs at least one class in large_vehicle_classes")
        object.__setattr__(self, "large_vehicle_classes", tuple(self.large_vehicle_classes))

    def tag(self, name: str) -> tuple[str, str]:
        return (SETTING_IDS[name], f"{name}={getattr(self, name)}")

    def large_classes(self) -> tuple[str, ...]:
        if self.large_vehicle_set == "default":
            return DEFAULT_LARGE_VEHICLE_CLASSES
        return self.large_vehicle_classes

    def changed_from_default(self) -> dict[str, object]:
        default = Chapter8Policy()
        return {f.name: getattr(self, f.name) for f in fields(self)
                if getattr(self, f.name) != getattr(default, f.name)}

    def as_dict(self) -> dict[str, object]:
        return {f.name: getattr(self, f.name) for f in fields(self)}


APPROVED_DEFAULT = Chapter8Policy()
