"""Chapter 6 inputs and their validation (checklist Section 3).

Field explanations here are the same text the Streamlit form will show.
E = error (blocks the calculation); W = warning (calculation proceeds, warning
printed on results and reports).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping

from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import registry

MOVEMENTS = ("L", "T", "R")
SURGE_LEVELS = {"LOW": "R6-09a", "HIGH": "R6-09b"}


@dataclass(frozen=True)
class Phase:
    id: str
    green: float  # displayed green G, s
    amber: float  # change interval, s
    all_red: float = 0.0  # clearance interval, s


@dataclass(frozen=True)
class MovementGroupInput:
    id: str
    movements: tuple[str, ...]  # subset of L, T, R
    width: float  # effective width used by the group, m (S10: exclusive RT width is user input)
    phases: tuple[str, ...]  # phase ids serving the group
    effective_green: float | None = None  # g, s (S3 user_input)
    initial_queue: float = 0.0  # Qb, PCU
    wr: float | None = None  # width blocked by standing right-turners, m (default R6-08a)
    bus_blockage_applies: bool | None = None  # needed when an approach has several groups and a bus stop
    surge_duration: float | None = None  # TR, s (Annexure 6G method only)


@dataclass(frozen=True)
class ApproachInput:
    id: str
    width: float  # approach width w, m
    groups: tuple[MovementGroupInput, ...]
    phf: float
    volumes_pcu: Mapping[str, float] | None = None  # per movement, PCU/h
    volumes_classified: Mapping[str, Mapping[str, float]] | None = None  # movement -> class -> veh/h
    lanes: int | None = None
    exclusive_left_lane: bool = False
    exclusive_right_lane: bool = False
    exclusive_right_phase: bool = False
    bus_stop_within_75m: bool = False
    bus_bay: bool = False
    buses_hinder_discharge: bool = True
    buses_per_hour: float = 0.0  # nB
    land_use: str | None = None  # Table 6G.1 key, for S11 land_use_table_6G1
    bus_blockage_time: float | None = None  # tb, for S11 user_value
    anticipation_effect: bool = False
    flare_effect: bool = False
    surge_level: str | None = None  # "LOW" (SR 1.15) / "HIGH" (SR 1.35), Table 6.5 method
    surge_ratio: float | None = None  # SR, Annexure 6G method


@dataclass(frozen=True)
class SignalizedInput:
    name: str
    cycle_length: float  # C, s
    phases: tuple[Phase, ...]
    approaches: tuple[ApproachInput, ...]
    analysis_period: float | None = None  # T, h; default R6-04
    lost_time: float | None = None  # L, s (S4 user_input)
    location: str = ""
    notes: str = ""


FIELD_HELP: dict[str, str] = {
    "cycle_length": "Overall cycle time as used in Eq. 6.6-6.14 (s).",
    "analysis_period": "Period over which flow is analysed (h); the manual's general value is 0.25 h (Sec. 6.5.4.2).",
    "lost_time": "Total lost time per cycle L for Eq. 6.8 (s). The manual does not define how to compute it.",
    "width": "Width at the stop line used effectively by discharging vehicles (m).",
    "phf": "Peak hour factor, converts hourly volume to peak flow rate (Eq. 6.1).",
    "buses_per_hour": "Buses stopping per hour nB; values above 200 are limited to 200 (Eq. 6.4).",
    "effective_green": "Effective green g (s). Not defined in the manual; the examples use G - amber.",
    "initial_queue": "Queue Qb at the start of the analysis period (PCU); 0 if none.",
    "group_width_rt": "Width of an exclusive right-turn group: user input. Annexure 6G suggests 3 m (hint only).",
}


def prefill_effective_green(phase: Phase) -> float:
    """S3 pre-fill shown in the form: G - amber, as both worked examples do. The user may change it."""
    return phase.green - phase.amber


def validate(inp: SignalizedInput, policy: Chapter6Policy) -> list[Issue]:
    issues: list[Issue] = []

    def E(code, msg, scope="intersection", fld="", src="", errata=()):
        issues.append(Issue("E", code, msg, scope, fld, src, tuple(errata)))

    def W(code, msg, scope="intersection", fld="", src="", errata=()):
        issues.append(Issue("W", code, msg, scope, fld, src, tuple(errata)))

    C = inp.cycle_length
    if not inp.name:
        E("name", "Intersection name is required.")
    if not C or C <= 0:
        E("cycle", "Cycle length C must be > 0.", fld="cycle_length")
    t_default = registry.get("R6-04")
    if inp.analysis_period is not None:
        if inp.analysis_period <= 0:
            E("T", "Analysis period T must be > 0.", fld="analysis_period")
        elif inp.analysis_period != t_default.value:
            W("T", f"T = {inp.analysis_period} h differs from the manual's general value {t_default.printed} h.",
              fld="analysis_period", src=t_default.source.cite())
    if inp.lost_time is not None and C and not (0 <= inp.lost_time < C):
        E("L", "Lost time L must be >= 0 and < C.", fld="lost_time")
    if policy.lost_time == "user_input" and inp.lost_time is None:
        W("L_blank", "Lost time L not given: XI (Eq. 6.8) will not be computed (S4 user_input).", fld="lost_time")

    phase_ids = [p.id for p in inp.phases]
    if not inp.phases:
        E("phases", "At least one phase is required.")
    if len(set(phase_ids)) != len(phase_ids):
        E("phase_ids", "Phase ids must be unique.")
    for p in inp.phases:
        if p.green <= 0:
            E("G", "Green time must be > 0.", f"phase {p.id}", "green")
        if p.amber < 0 or p.all_red < 0:
            E("Y", "Amber and all-red must be >= 0.", f"phase {p.id}", "amber")
    if inp.phases and C and C > 0:
        total = sum(p.green + p.amber + p.all_red for p in inp.phases)
        if abs(total - C) > 1e-9:
            W("cycle_sum", f"Cycle length C = {C} s differs from the sum of phase intervals "
                           f"{total} s (S12). C as entered is used.", errata=("E6-05",))

    if not inp.approaches:
        E("approaches", "At least one approach is required.")
    if len({a.id for a in inp.approaches}) != len(inp.approaches):
        E("approach_ids", "Approach ids must be unique.")
    served = set()
    cal_lo, cal_hi = registry.get("R6-05a"), registry.get("R6-05b")
    cap = registry.get("R6-06d")
    pcu = registry.get("R6-02").by_key()
    limit = registry.get("R6-03")
    land_use = registry.get("R6-07")

    for a in inp.approaches:
        sc = f"approach {a.id}"
        if a.width <= 0:
            E("w", "Approach width must be > 0.", sc, "width")
        elif not (cal_lo.value <= a.width <= cal_hi.value):
            W("w_range", f"Approach width {a.width} m is outside the 7-10.5 m range on which Eq. 6.2 was "
                         "calibrated; the manual sets the other pieces by expert judgment (p. 6-9).", sc, "width",
              registry.get("R6-05").source.cite())
        if not (0 < a.phf <= 1):
            E("phf", "PHF must be > 0 and <= 1.", sc, "phf")
        if a.lanes is not None and a.lanes < 1:
            E("lanes", "Number of lanes must be >= 1.", sc, "lanes")
        if (a.volumes_pcu is None) == (a.volumes_classified is None):
            E("volumes", "Give volumes either in PCU/h or classified by vehicle type (not both, not neither).", sc)
        vols = a.volumes_pcu or {}
        for m, v in vols.items():
            if m not in MOVEMENTS:
                E("movement", f"Unknown movement {m!r}.", sc)
            if v < 0:
                E("vol", f"Volume for {m} must be >= 0.", sc)
        if a.volumes_classified is not None:
            total = heavy = bus = 0.0
            for m, by_cls in a.volumes_classified.items():
                if m not in MOVEMENTS:
                    E("movement", f"Unknown movement {m!r}.", sc)
                for cls, n in by_cls.items():
                    if cls not in pcu:
                        E("class", f"Unknown vehicle class {cls!r} (Table 6.2).", sc)
                    if n < 0:
                        E("vol", f"Count for {m}/{cls} must be >= 0.", sc)
                    total += n
                    heavy += n if cls == "HCV" else 0
                    bus += n if cls == "BUS" else 0
            if total > 0:
                for label, share in (("Heavy goods vehicles (HCV)", heavy / total), ("Buses", bus / total)):
                    if share * 100 > limit.value:
                        W("pcu_validity",
                          f"{label} are {share * 100:.1f}% of the approach volume. Table 6.3 PCU values are valid "
                          "when this is 'not more than 15 %' (footnote) / 'less than 15% each' (text, p. 6-7). "
                          "Results use Table 6.3 values outside their stated validity.",
                          sc, "volumes_classified", limit.source.cite(), ("E6-17",))
        if a.buses_per_hour < 0:
            E("nB", "Buses per hour must be >= 0.", sc, "buses_per_hour")
        elif a.buses_per_hour > cap.value:
            W("nB_cap", f"nB = {a.buses_per_hour} buses/h is limited to {cap.printed} (Eq. 6.4).", sc,
              "buses_per_hour", cap.source.cite())
        if policy.bus_blockage_time == "land_use_table_6G1" and a.bus_stop_within_75m:
            if a.land_use not in land_use.columns:
                E("land_use", f"Land use must be one of {land_use.columns} (Table 6G.1).", sc, "land_use")
        if policy.bus_blockage_time == "user_value" and a.bus_stop_within_75m:
            if a.bus_blockage_time is None or a.bus_blockage_time <= 0:
                E("tb", "Bus blockage time tb must be given and > 0 (S11 user_value).", sc, "bus_blockage_time")
            else:
                known = {registry.get("R6-06a").value} | {land_use.value("tb", c) for c in land_use.columns}
                if a.bus_blockage_time not in known:
                    W("tb_value", f"tb = {a.bus_blockage_time} s is not a value printed in the manual "
                                  "(18 s or Table 6G.1).", sc, "bus_blockage_time")
        if a.anticipation_effect or a.flare_effect:
            if policy.surge_method == "table_6_5" and a.flare_effect and a.surge_level not in SURGE_LEVELS:
                E("SR_level", "Table 6.5 needs surge level LOW (SR 1.15) or HIGH (SR 1.35) for flare cases.",
                  sc, "surge_level")
            if policy.surge_method == "annexure_6g" and a.flare_effect and (a.surge_ratio is None
                                                                             or a.surge_ratio < 1):
                E("SR", "Annexure 6G method needs a surge ratio SR >= 1 for flare cases.", sc, "surge_ratio")

        moves_seen: list[str] = []
        gids = [g.id for g in a.groups]
        if not a.groups:
            E("groups", "Each approach needs at least one movement group (Table 6.4).", sc)
        if len(set(gids)) != len(gids):
            E("group_ids", "Movement group ids must be unique within an approach.", sc)
        for g in a.groups:
            gs = f"group {g.id}"
            if not g.movements or any(m not in MOVEMENTS for m in g.movements):
                E("group_moves", "Group movements must be a non-empty subset of L, T, R.", gs)
            moves_seen.extend(g.movements)
            if g.width <= 0:
                E("gw", "Group width must be > 0.", gs, "width")
            if not g.phases:
                E("group_phase", "Each group must be served by at least one phase.", gs)
            for pid in g.phases:
                if pid not in phase_ids:
                    E("group_phase", f"Phase {pid!r} is not defined.", gs)
                served.add(pid)
            if policy.effective_green == "user_input":
                if g.effective_green is None:
                    E("g", "Effective green g is required (S3 user_input; the form pre-fills G - amber).", gs,
                      "effective_green")
            elif len(g.phases) != 1:
                E("g_multi", "G - amber can be computed only for a group served by one phase; enter g.", gs)
            if g.effective_green is not None and C and not (0 < g.effective_green < C):
                E("g_range", "Effective green must be > 0 and < C.", gs, "effective_green")
            if g.initial_queue < 0:
                E("Qb", "Initial queue Qb must be >= 0.", gs, "initial_queue")
            if g.wr is not None and not (0 < g.wr < g.width):
                E("wr", "wr must be > 0 and < group width.", gs, "wr")
            if policy.surge_method == "annexure_6g" and (a.anticipation_effect or a.flare_effect):
                if g.surge_duration is None or g.surge_duration < 0:
                    E("TR", "Annexure 6G method needs the surge duration TR (s).", gs, "surge_duration")
            if (a.bus_stop_within_75m and a.buses_hinder_discharge and not a.bus_bay and len(a.groups) > 1
                    and g.bus_blockage_applies is None):
                E("fbb_group", "This approach has a bus stop and several movement groups: state whether bus "
                               "blockage applies to this group (the manual does not say which group).", gs,
                  "bus_blockage_applies")
            if len(g.phases) != 1 and policy.surge_green == "displayed_G" and (a.anticipation_effect
                                                                                or a.flare_effect):
                E("surge_phase", "Table 6.5 row needs the green of one phase; group is served by several.", gs)
        if sorted(moves_seen) != sorted(set(moves_seen)):
            E("dup_move", "Each movement must belong to exactly one group.", sc)
        missing = [m for m, v in (a.volumes_pcu or {}).items() if v > 0 and m not in moves_seen]
        missing += [m for m in (a.volumes_classified or {}) if m not in moves_seen
                    and sum((a.volumes_classified or {})[m].values()) > 0]
        if missing:
            E("unassigned", f"Movements with volume but no group: {sorted(set(missing))}.", sc)
        total_volume = sum((a.volumes_pcu or {}).values()) + sum(
            n for by_cls in (a.volumes_classified or {}).values() for n in by_cls.values())
        if total_volume <= 0:
            E("vol_zero", "The approach has no volume. Eq. 6.15 weights group delays by volume, so it is "
                          "undefined for an approach with zero volume; enter its volumes or remove the approach.",
              sc, src=registry.get("Eq 6.15").source.cite())
        gsum = sum(g.width for g in a.groups)
        if a.groups and abs(gsum - a.width) > 1e-9:
            W("gw_sum", f"Sum of group widths {gsum} m differs from approach width {a.width} m.", sc)
        if a.exclusive_right_lane and not a.exclusive_left_lane and not any(g.movements == ("R",)
                                                                          for g in a.groups):
            W("pattern", "Exclusive right-turn lane without its own group is not one of the Table 6.4 patterns.",
              sc)
    for pid in phase_ids:
        if pid not in served:
            W("phase_unused", f"Phase {pid} serves no movement group.", f"phase {pid}")
    return issues
