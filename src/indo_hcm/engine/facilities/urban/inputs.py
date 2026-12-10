"""Chapter 5 inputs and validation."""

from __future__ import annotations

from dataclasses import dataclass, field

from indo_hcm.engine.facilities.urban.policy import Chapter5Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import ch05_registry as registry
from indo_hcm.refdata.ch05_urban_roads import CLASSES, DIVIDED_TYPES, EIGHT, ROAD_TYPES, TEN, TWO

ANALYSES = ("operational", "design")
PARKING = ("none", "long_term", "short_term")
BUS_STOPS = ("none", "kerbside", "bus_bay")
CAPACITY_BASIS = ("table", "operating_speed")
FIELD_HELP = {
    "volumes": "Hourly volume by class (veh/h): one direction for divided roads, both directions for the two-lane "
               "undivided road (Table 5.4).",
    "operating_speed": "85th percentile free speed of cars (km/h), at least 100 cars (Sec. 5.4.5). Divided roads "
                       "only.",
    "stream_speed": "Space mean speed of the stream (km/h), for the percentage of free-flow speed.",
    "parking_value": "Long-term parking: % of segment length occupied (Table 5.9). Short-term parking: parking "
                     "manoeuvres per km per hour, in and out counted separately (Table 5.10).",
    "access_movements": "Vehicles entering and leaving the segment from access points per hour (Table 5.12). Leave "
                        "blank if there are no access points.",
    "growth_rate": "Traffic growth, % per year (Example 5.5.3).",
}


@dataclass(frozen=True)
class UrbanRoadInput:
    name: str
    road_type: str = "FOUR_LANE_DIVIDED"
    analysis: str = "operational"
    flow_input: str = "classified"
    volumes: dict[str, float] = field(default_factory=dict)
    flow_pcu: float | None = None
    capacity_basis: str = "table"
    operating_speed: float | None = None
    stream_speed: float | None = None
    ffs: float | None = None
    parking: str = "none"
    parking_value: float | None = None
    bus_stop: str = "none"
    buses_per_hour: float | None = None
    access_movements: float | None = None
    growth_rate: float = 0.0
    years: int = 0
    site_pcu: dict[str, float] = field(default_factory=dict)
    location: str = ""
    notes: str = ""


def _e(code, msg, fld=""):
    return Issue("E", code, msg, "segment", fld)


def _w(code, msg, fld="", src="", errata=()):
    return Issue("W", code, msg, "segment", fld, src, tuple(errata))


def validate(inp: UrbanRoadInput, policy: Chapter5Policy) -> list[Issue]:
    out: list[Issue] = []
    if inp.analysis not in ANALYSES:
        out.append(_e("analysis", f"Analysis must be one of {ANALYSES}.", "analysis"))
    if inp.analysis == "operational" and inp.road_type not in ROAD_TYPES:
        out.append(_e("road_type", f"Road type must be one of {ROAD_TYPES}.", "road_type"))
    for k, v in inp.volumes.items():
        if k not in CLASSES:
            out.append(_e("vehicle_class", f"Vehicle class {k!r} has no Chapter 5 PCU (Tables 5.2/5.3).", "volumes"))
        elif v < 0:
            out.append(_e("volume_negative", f"Volume of {k} is negative.", "volumes"))
    for k, v in inp.site_pcu.items():
        if k not in CLASSES or not v > 0:
            out.append(_e("site_pcu", f"Site PCU for {k!r} must be a positive value for a Chapter 5 class.",
                          "site_pcu"))
    if inp.flow_input == "pcu":
        if inp.flow_pcu is None or not inp.flow_pcu > 0:
            out.append(_e("flow_pcu", "Flow in PCU/h must be positive.", "flow_pcu"))
    elif not sum(v for v in inp.volumes.values() if v > 0) > 0:
        out.append(_e("volumes_missing", "No traffic volume given.", "volumes"))
    if inp.analysis == "design":
        if inp.growth_rate < 0 or inp.years < 0:
            out.append(_e("growth", "Growth rate and years must not be negative.", "growth_rate"))
        return out
    if inp.capacity_basis not in CAPACITY_BASIS:
        out.append(_e("capacity_basis", f"Capacity basis must be one of {CAPACITY_BASIS}.", "capacity_basis"))
    elif inp.capacity_basis == "operating_speed":
        lo, hi = registry.get("R5-13a").value, registry.get("R5-13b").value
        if inp.road_type == TWO:
            out.append(_e("operating_speed_undivided", "Eq 5.4 is for divided roads only.", "capacity_basis"))
        elif inp.operating_speed is None or not lo <= inp.operating_speed <= hi:
            out.append(_e("operating_speed", f"Operating speed must be within {lo:g}-{hi:g} km/h (Sec. 5.4.5, "
                                             "E5-04).", "operating_speed"))
    for f in ("stream_speed", "ffs"):
        v = getattr(inp, f)
        if v is not None and not v > 0:
            out.append(_e(f, f"{f} must be positive.", f))
    if inp.parking not in PARKING:
        out.append(_e("parking", f"Parking must be one of {PARKING}.", "parking"))
    elif inp.parking != "none" and (inp.parking_value is None or inp.parking_value < 0 or
                                    (inp.parking == "long_term" and inp.parking_value > 100)):
        out.append(_e("parking_value", "Give the parking intensity (% of length 0-100, or manoeuvres/km/h >= 0).",
                      "parking_value"))
    if inp.bus_stop not in BUS_STOPS:
        out.append(_e("bus_stop", f"Bus stop must be one of {BUS_STOPS}.", "bus_stop"))
    elif inp.bus_stop != "none" and (inp.buses_per_hour is None or inp.buses_per_hour < 0):
        out.append(_e("buses_per_hour", "Give the bus arrivals per hour.", "buses_per_hour"))
    if inp.access_movements is not None and inp.access_movements < 0:
        out.append(_e("access_movements", "Access movements must not be negative.", "access_movements"))
    if inp.road_type in (EIGHT, TEN):
        out.append(_w("wide_road", "Eight- and ten-lane capacities were measured with signal spacing of about 1-3 km "
                                   "and apply to similar sites (Sec. 5.4.4).", "road_type",
                      registry.get("R5-11").source.cite()))
    if inp.capacity_basis == "operating_speed" and inp.operating_speed is not None and inp.road_type in DIVIDED_TYPES:
        t_lo, t_hi = registry.get("R5-13c").value, registry.get("R5-13d").value
        if not t_lo <= inp.operating_speed <= t_hi:
            out.append(_w("operating_speed_table", f"Operating speed outside the {t_lo:g}-{t_hi:g} km/h of Table 5.5; "
                                                   "Eq 5.4 is applied within the 40-80 km/h stated in the text.",
                          "operating_speed", registry.get("R5-12").source.cite(), ("E5-04",)))
    if (inp.stream_speed is None) != (inp.ffs is None):
        out.append(_w("ffs_incomplete", "Percentage of FFS needs both stream speed and FFS.", "ffs"))
    if inp.site_pcu:
        out.append(_w("site_specific", "Site PCU values replace the table medians for: " + ", ".join(
            sorted(inp.site_pcu)) + ".", "site_pcu"))
    return out
