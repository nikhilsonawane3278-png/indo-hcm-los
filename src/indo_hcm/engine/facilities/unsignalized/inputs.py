"""Chapter 8 inputs and their validation (approved checklist, Section 3).

E = error (blocks the calculation); W = warning (calculation proceeds, warning
printed on results and reports). Every value checked against the manual is read
from the Chapter 8 registry.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Mapping

from indo_hcm.engine.facilities.unsignalized.policy import Chapter8Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import ch08_registry as registry

FOUR_LANE = "FOUR_LANE_DIVIDED"
TWO_LANE = "TWO_LANE_UNDIVIDED"
CONFIGURATIONS = (FOUR_LANE, TWO_LANE)
BASE_CONDITION_IDS = tuple(f"R8-28{c}" for c in "abcdefg")


def movements():
    """Table 8.2 / Figure 8.8 entries, keyed by movement number."""
    return {m.number: m for m in registry.get("R8-02").entries}


def input_classes() -> tuple[str, ...]:
    """Vehicle class keys accepted as input: Table 8.3 rows, with the two two-wheeler rows as one class."""
    keys: list[str] = []
    for e in registry.get("R8-03").entries:
        k = e.vehicle_class if e.vehicle_class == "TW" else e.key
        if k not in keys:
            keys.append(k)
    return tuple(keys)


def major_left_turns() -> tuple[int, ...]:
    """Major-street left turns (movements 3 and 6, Figure 8.8)."""
    return tuple(n for n, m in movements().items() if m.road == "major" and m.turn == "LT")


def legs_allowed() -> tuple[int, ...]:
    return (len({m.approach for m in movements().values() if m.in_three_leg}),
            len({m.approach for m in movements().values()}))


@dataclass(frozen=True)
class UnsignalizedInput:
    name: str
    legs: int  # 3 or 4 (Sec. 8.4)
    major_configuration: str  # FOUR_LANE_DIVIDED or TWO_LANE_UNDIVIDED (Tables 8.6-8.8)
    volumes: Mapping[int, Mapping[str, float]]  # movement number -> class key -> veh/h (peak 1 hour, Table 8.4)
    # Major left-turn channelization (S8-8). None = default for the configuration:
    # four-lane divided -> channelized or flared; two-lane undivided -> not channelized (p. 8-9).
    lt3_channelized: bool | None = None  # movement 3 (approach A)
    lt6_channelized: bool | None = None  # movement 6 (approach B)
    base_conditions: Mapping[str, bool] = field(default_factory=dict)  # R8-28a..g -> condition met?
    site_critical_gap: Mapping[int, float] = field(default_factory=dict)  # Annexure 8A override, s
    site_pcu: Mapping[str, float] = field(default_factory=dict)  # Annexure 8B override, by Table 8.3 row key
    location: str = ""
    notes: str = ""

    def given_channelization(self, movement: int) -> bool | None:
        first, second = major_left_turns()
        if movement == first:
            return self.lt3_channelized
        if movement == second:
            return self.lt6_channelized
        raise ValueError(f"movement {movement} is not a major left turn")

    def channelized(self, movement: int) -> bool:
        """Effective channelization of major left-turn movement 3 or 6 (S8-8 input)."""
        given = self.given_channelization(movement)
        if given is not None:
            return given
        return self.major_configuration == FOUR_LANE


FIELD_HELP: dict[str, str] = {
    "legs": "Number of intersecting approaches: 3 or 4 (Sec. 8.4).",
    "major_configuration": "Major street type. Only the two in Tables 8.6-8.8: four-lane divided or two-lane "
                           "undivided.",
    "volumes": "Classified peak 1-hour count per movement (Table 8.4), vehicles per hour, by Table 8.3 class.",
    "lt3_channelized": "Is major left turn 3 channelized or flared? Default: yes on four-lane divided; on two-lane "
                       "undivided the manual treats it as not channelized (p. 8-9).",
    "lt6_channelized": "Is major left turn 6 channelized or flared? Same rule as movement 3.",
    "base_conditions": "Sec. 8.3 base conditions; a 'no' makes the intersection non-base (S8-7).",
    "site_critical_gap": "Optional site-specific critical gap per analysed movement from the Occupancy Time Method "
                         "(Annexure 8A). Off by default; labelled site-specific.",
    "site_pcu": "Optional site-specific PCU per Table 8.3 row from Annexure 8B (Eq. 8C.1). Off by default; labelled "
                "site-specific.",
}


def validate(inp: UnsignalizedInput, policy: Chapter8Policy) -> list[Issue]:
    issues: list[Issue] = []
    moves = movements()
    classes = input_classes()
    pcu_keys = {e.key for e in registry.get("R8-03").entries}
    s83 = registry.get("R8-28a").source.cite()

    def err(code, msg, field_="", scope="intersection", src="", errata=()):
        issues.append(Issue("E", code, msg, scope, field_, src, tuple(errata)))

    def warn(code, msg, field_="", scope="intersection", src="", errata=()):
        issues.append(Issue("W", code, msg, scope, field_, src, tuple(errata)))

    # geometry
    if inp.legs not in legs_allowed():
        err("legs", f"Number of legs must be 3 or 4 (Sec. 8.4); got {inp.legs!r}.", "legs",
            src=registry.get("R8-29b").source.cite())
    if inp.major_configuration not in CONFIGURATIONS:
        err("configuration", f"Major street configuration {inp.major_configuration!r} is not covered by Tables "
            f"8.6-8.8 (four-lane divided or two-lane undivided only). No values are approximated.",
            "major_configuration", src=registry.get("R8-17").source.cite(), errata=("E8-16",))

    # volumes
    if not inp.volumes:
        err("volumes_missing", "No movement volumes given.", "volumes")
    for m, counts in inp.volumes.items():
        if m not in moves:
            err("movement", f"Movement {m!r} does not exist (Figure 8.8 numbers 1-12).", "volumes")
            continue
        scope = f"movement {m}"
        for cls, n in counts.items():
            if cls not in classes:
                err("vehicle_class", f"Vehicle class {cls!r} is not a Table 8.3 class (accepted: {', '.join(classes)}). "
                    "'All heavy vehicles' is not offered (S8-11).", "volumes", scope, errata=("E8-04",))
                continue
            if not isinstance(n, (int, float)) or isinstance(n, bool) or not math.isfinite(n):
                err("volume_value", f"Count for {cls} must be a number.", "volumes", scope)
            elif n < 0:
                err("volume_negative", f"Count for {cls} is negative ({n}).", "volumes", scope)
            elif n != int(n):
                err("volume_integer", f"Count for {cls} must be a whole number of vehicles in the peak hour ({n}).",
                    "volumes", scope)
        if inp.legs == legs_allowed()[0] and not moves[m].in_three_leg and any(counts.values()):
            err("three_leg_movement", f"Movement {m} does not exist at a three-legged intersection "
                "(Figure 8.8 (a): movements 1, 2, 5, 6, 7, 9).", "volumes", scope,
                src=registry.get("R8-02").source.cite())

    if inp.legs in legs_allowed():
        missing = [n for n, m in moves.items() if n not in inp.volumes
                   and (inp.legs != legs_allowed()[0] or m.in_three_leg)]
        if missing and inp.volumes:
            warn("volume_not_given", f"No volume given for movement(s) {missing}; taken as 0 veh/h.", "volumes")

    # S8-2 user-selected large-vehicle classes
    if policy.large_vehicle_set == "user_selected":
        bad = [c for c in policy.large_vehicle_classes if c not in classes]
        if bad:
            err("large_vehicle_class", f"S8-2: unknown classes {bad}.", "policy")

    # S8-3 / S8-6: blank cells for the chosen column
    if inp.major_configuration in CONFIGURATIONS:
        for table_id in ("R8-17", "R8-19"):
            t = registry.get(table_id)
            for row in {m.analysis_row for m in moves.values() if m.analysis_row}:
                key = f"{inp.major_configuration}|{row}"
                if t.is_blank(key, policy.gap_column):
                    needed = [n for n, m in moves.items() if m.analysis_row == row
                              and (inp.legs != legs_allowed()[0] or m.in_three_leg)]
                    if needed and not all(n in inp.site_critical_gap for n in needed):
                        err("blank_cell", f"{t.source.item} has no value ('-') for column {policy.gap_column}, row "
                            f"'{t.row_labels_as_printed[key]}'. The manual gives none (insufficient sample) and no "
                            "value is filled in (S8-6). Choose another column (S8-3) or give a site-specific "
                            "critical gap (Annexure 8A).", "policy", src=t.source.cite(), errata=("E8-22",))

    # S8-8 inputs on a two-lane street
    if inp.major_configuration == TWO_LANE:
        for mv, given in ((3, inp.lt3_channelized), (6, inp.lt6_channelized)):
            if given:
                warn("lt_two_lane", f"Movement {mv} marked channelized on a two-lane undivided major street. The "
                     "manual treats two-lane left turns as not channelized (p. 8-9); Eq. 8.3, 8.4, 8.11 and 8.12 are "
                     "used as printed.", f"lt{mv}_channelized", src=registry.get("R8-27b").source.cite(),
                     errata=("E8-26",))
    if policy.left_turn_rule == "as_printed" and inp.major_configuration == FOUR_LANE:
        for mv in (3, 6):
            if not inp.channelized(mv):
                warn("lt_as_printed", f"Movement {mv} is not channelized, but S8-8 'as_printed' keeps Eq. 8.1, 8.2, "
                     "8.9 and 8.10 without the left-turn term (pp. 8-9, 8-11 say to add it).",
                     f"lt{mv}_channelized", src=registry.get("R8-27a").source.cite(), errata=("E8-26",))

    # base conditions (Sec. 8.3, S8-7)
    for key in inp.base_conditions:
        if key not in BASE_CONDITION_IDS:
            err("base_condition_key", f"Unknown base condition {key!r} (expected {', '.join(BASE_CONDITION_IDS)}).",
                "base_conditions")
    failed = [k for k in BASE_CONDITION_IDS if inp.base_conditions.get(k) is False]
    unknown = [k for k in BASE_CONDITION_IDS if k not in inp.base_conditions]
    if failed:
        text = "; ".join(registry.get(k).summary for k in failed)
        msg = (f"Non-base intersection (Sec. 8.3): {text}. The manual says adjustment factors are needed but gives "
               "none; results are for base conditions only.")
        if policy.non_base == "block":
            err("non_base", msg + " Blocked by S8-7.", "base_conditions", src=s83, errata=("E8-21",))
        else:
            warn("non_base", msg, "base_conditions", src=s83, errata=("E8-21",))
    if unknown:
        warn("base_unconfirmed", f"Base conditions not confirmed: {', '.join(unknown)} (Sec. 8.3).",
             "base_conditions", src=s83)

    # site-specific overrides (Annexures 8A, 8B)
    for m, tc in inp.site_critical_gap.items():
        if m not in moves or moves[m].analysis_row is None:
            err("site_tc_movement", f"Site-specific critical gap given for movement {m!r}, which is not analysed "
                "(only 1, 4, 7, 8, 10, 11).", "site_critical_gap")
        elif not isinstance(tc, (int, float)) or not math.isfinite(tc) or tc <= 0:
            err("site_tc_value", f"Site-specific critical gap for movement {m} must be > 0 s.", "site_critical_gap")
    for k, p in inp.site_pcu.items():
        if k not in pcu_keys:
            err("site_pcu_key", f"Site-specific PCU given for {k!r}, which is not a Table 8.3 row.", "site_pcu")
        elif not isinstance(p, (int, float)) or not math.isfinite(p) or p <= 0:
            err("site_pcu_value", f"Site-specific PCU for {k} must be > 0.", "site_pcu")
    if inp.site_critical_gap or inp.site_pcu:
        warn("site_specific", "Site-specific values from Annexure 8A/8B are used in place of the chapter tables for: "
             + ", ".join([f"tc movement {m}" for m in inp.site_critical_gap] + [f"PCU {k}" for k in inp.site_pcu])
             + ".", "site", errata=("E8-24",) if inp.site_critical_gap else ())
    return issues
