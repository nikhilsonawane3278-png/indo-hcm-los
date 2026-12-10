"""Chapter 9 inputs and validation."""

from __future__ import annotations

from dataclasses import dataclass

from indo_hcm.engine.facilities.pedestrian.policy import Chapter9Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import ch09_registry as registry
from indo_hcm.refdata.ch09_pedestrian import ATTRIBUTES, FACILITIES, LAND_USES, OBSTACLES

NONE = "NONE"
FOOTPATH_TASKS = ("plos", "plos_qos", "qos", "design")
DESIGN_LOS = ("A", "B", "C")  # Sec. 9.7.1 (R9-02): never worse than C
LIMITED_LOS = ("D", "E")
FIELD_HELP = {
    "width": "Total measured width of the facility (m).",
    "edge": "Edge condition on this side (Table 9.7 shy distance); 'none' if nothing.",
    "extra_shy": "Shy distance of other obstructions along the facility (m), e.g. a light pole (Table 9.7).",
    "peak_count": "Peak pedestrian count observed in the counting period (both directions).",
    "period_min": "Length of the counting period in minutes (the examples use 15 min).",
    "delays": "Observed delays of individual pedestrians (s), separated by commas.",
    "avg_delay": "Average pedestrian delay from field observation (s); used when no individual delays are given.",
    "rating": "Satisfaction rating Bi, 1 (poor) to 5 (excellent), Annexure 9E.",
    "weight_land_use": "Land use whose importance weights (Table 9E.5) are used; blank = the facility's land use.",
    "design_rate": "Design unit flow (ped/min/m); blank = upper limit of the target LOS band.",
}


@dataclass(frozen=True)
class PedestrianInput:
    name: str
    facility_type: str = "footpath"
    footpath_task: str = "plos"
    land_use: str = "COMMERCIAL"
    width: float | None = None
    edge_left: str = NONE
    edge_right: str = NONE
    extra_shy: float = 0.0
    peak_count: float | None = None
    period_min: float | None = None
    growth_rate: float = 0.0
    years: int = 0
    speed: float | None = None
    target_los: str = "C"
    design_rate: float | None = None
    delays: str = ""
    avg_delay: float | None = None
    weight_land_use: str = ""
    rating_1: int | None = None
    rating_2: int | None = None
    rating_3: int | None = None
    rating_4: int | None = None
    rating_5: int | None = None
    rating_6: int | None = None
    rating_7: int | None = None
    rating_8: int | None = None
    rating_9: int | None = None
    rating_10: int | None = None
    location: str = ""
    notes: str = ""

    def ratings(self) -> list[int | None]:
        return [getattr(self, f"rating_{i + 1}") for i in range(len(ATTRIBUTES))]

    @property
    def needs_flow(self) -> bool:
        return self.facility_type in ("stairway", "fob") or (
            self.facility_type == "footpath" and self.footpath_task != "qos")

    @property
    def needs_ratings(self) -> bool:
        return self.facility_type == "footpath" and self.footpath_task in ("qos", "plos_qos")


def parse_delays(text: str) -> list[float]:
    return [float(x) for x in text.replace(";", ",").replace("\n", ",").split(",") if x.strip()]


def _e(code, msg, fld=""):
    return Issue("E", code, msg, "pedestrian", fld)


def _w(code, msg, fld="", src="", errata=()):
    return Issue("W", code, msg, "pedestrian", fld, src, tuple(errata))


def validate(inp: PedestrianInput, policy: Chapter9Policy) -> list[Issue]:
    out: list[Issue] = []
    if inp.facility_type not in FACILITIES:
        return [_e("facility_type", f"Facility type must be one of {', '.join(FACILITIES)}.", "facility_type")]
    if inp.facility_type == "footpath":
        if inp.footpath_task not in FOOTPATH_TASKS:
            out.append(_e("footpath_task", "Unknown footpath task.", "footpath_task"))
        if inp.land_use not in LAND_USES:
            out.append(_e("land_use", "Choose a land use of Table 9.10.", "land_use"))
    if inp.facility_type == "crosswalk":
        try:
            d = parse_delays(inp.delays)
        except ValueError:
            return out + [_e("delays", "Delays must be numbers separated by commas.", "delays")]
        if any(x < 0 for x in d):
            out.append(_e("delays", "Delays cannot be negative.", "delays"))
        if not d and (inp.avg_delay is None or inp.avg_delay < 0):
            out.append(_e("delay_missing", "Give observed pedestrian delays or their average (field data; the "
                                           "chapter has no delay model, E9-01).", "delays"))
        return out
    if inp.needs_flow:
        for side in ("edge_left", "edge_right"):
            if getattr(inp, side) not in (NONE, *OBSTACLES):
                out.append(_e("edge", f"Unknown edge condition {getattr(inp, side)!r} (Table 9.7).", side))
        if inp.width is None or not inp.width > 0:
            out.append(_e("width", "Total width must be positive.", "width"))
        if inp.extra_shy < 0:
            out.append(_e("extra_shy", "Shy distance cannot be negative.", "extra_shy"))
        if inp.peak_count is None or inp.peak_count < 0:
            out.append(_e("peak_count", "Give the observed peak pedestrian count.", "peak_count"))
        if inp.period_min is None or not inp.period_min > 0:
            out.append(_e("period_min", "Counting period (min) must be positive.", "period_min"))
        if inp.growth_rate < 0 or inp.years < 0:
            out.append(_e("growth", "Growth rate and years cannot be negative.", "growth_rate"))
        if inp.speed is not None and not inp.speed > 0:
            out.append(_e("speed", "Speed must be positive.", "speed"))
        if inp.facility_type == "footpath" and inp.footpath_task == "design":
            if inp.target_los not in DESIGN_LOS + LIMITED_LOS:
                out.append(_e("target_los", "Target LOS must be A to E.", "target_los"))
            elif inp.target_los not in DESIGN_LOS:
                out.append(_w("target_los", "Section 9.7.1: LOS must not be worse than C in design.", "target_los",
                              registry.get("R9-02").source.cite()))
            if inp.design_rate is not None and not inp.design_rate > 0:
                out.append(_e("design_rate", "Design flow rate must be positive.", "design_rate"))
    if inp.needs_ratings:
        lo, hi = registry.get("R9-15a").value, registry.get("R9-15b").value
        if inp.weight_land_use and inp.weight_land_use not in LAND_USES:
            out.append(_e("weight_land_use", "Unknown land use for the weights.", "weight_land_use"))
        for i, b in enumerate(inp.ratings()):
            if b is None or not lo <= b <= hi:
                out.append(_e("rating", f"Satisfaction rating B{i + 1} must be 1 to 5 (Annexure 9E).",
                              f"rating_{i + 1}"))
    return out
