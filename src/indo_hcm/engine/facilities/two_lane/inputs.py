"""Chapter 2 inputs and validation."""

from __future__ import annotations

from dataclasses import dataclass, field

from indo_hcm.engine.facilities.two_lane.policy import Chapter2Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import ch02_registry as registry
from indo_hcm.refdata.ch02_two_lane import CLASSES, ROAD_TYPES, SINGLE, TWO

CAPACITY_BASIS = ("operating_speed", "roughness", "operating_speed_from_iri", "hill", "given")
FIELD_HELP = {
    "volumes": "Two-way hourly volume by class (veh/h). Mini buses have no Chapter 2 PCU (E2-14).",
    "operating_speed": "85th percentile free-flow speed of standard cars (km/h), headway 8 s or more, at least 100 "
                       "cars (Sec. 2.6.1).",
    "width": "Carriageway width (m). Leave blank for the base width (7.0 / 5.5 / 3.75 m).",
    "split": "Share of the two-way flow in the heavier direction, % (50-100).",
    "base_capacity": "Measured base capacity (PCU/h, two-way), e.g. from a site speed-flow study.",
    "aadt_pcu": "Optional: AADT in PCU/day for the Table 2.9 service-volume check (two lane only).",
}


@dataclass(frozen=True)
class TwoLaneInput:
    name: str
    road_type: str = TWO
    flow_input: str = "classified"
    volumes: dict[str, float] = field(default_factory=dict)
    flow_pcu: float | None = None
    capacity_basis: str = "operating_speed"
    operating_speed: float | None = None
    iri: float | None = None
    gradient: float | None = None
    curvature: float | None = None
    base_capacity: float | None = None
    width: float | None = None
    paved_shoulder: float = 0.0
    split: float | None = None  # None = even split (first column of Table 2.8)
    aadt_pcu: float | None = None
    site_pcu: dict[str, float] = field(default_factory=dict)
    location: str = ""
    notes: str = ""


def _e(code, msg, fld=""):
    return Issue("E", code, msg, "segment", fld)


def _w(code, msg, fld="", src="", errata=()):
    return Issue("W", code, msg, "segment", fld, src, tuple(errata))


def validate(inp: TwoLaneInput, policy: Chapter2Policy) -> list[Issue]:
    out: list[Issue] = []
    if inp.road_type not in ROAD_TYPES:
        out.append(_e("road_type", f"Road type must be one of {ROAD_TYPES}.", "road_type"))
        return out
    for k, v in inp.volumes.items():
        if k not in CLASSES:
            out.append(_e("vehicle_class", f"Vehicle class {k!r} has no Chapter 2 PCU (Table 2.4).", "volumes"))
        elif v < 0:
            out.append(_e("volume_negative", f"Volume of {k} is negative.", "volumes"))
    for k, v in inp.site_pcu.items():
        if k not in CLASSES or not v > 0:
            out.append(_e("site_pcu", f"Site PCU for {k!r} must be a positive value for a Chapter 2 class.",
                          "site_pcu"))
    if inp.flow_input == "pcu":
        if inp.flow_pcu is None or not inp.flow_pcu > 0:
            out.append(_e("flow_pcu", "Two-way flow in PCU/h must be positive.", "flow_pcu"))
    elif not sum(v for v in inp.volumes.values() if v > 0) > 0:
        out.append(_e("volumes_missing", "No traffic volume given.", "volumes"))
    b = inp.capacity_basis
    if b not in CAPACITY_BASIS:
        out.append(_e("capacity_basis", f"Capacity basis must be one of {CAPACITY_BASIS}.", "capacity_basis"))
    elif b == "operating_speed" and (inp.operating_speed is None or not inp.operating_speed > 0):
        out.append(_e("operating_speed", "Operating speed (km/h) is required.", "operating_speed"))
    elif b in ("roughness", "operating_speed_from_iri") and (inp.iri is None or inp.iri < 0):
        out.append(_e("iri", "Roughness IRI (m/km) is required.", "iri"))
    elif b == "operating_speed_from_iri" and inp.road_type == SINGLE:
        out.append(_e("vos_iri_single", "No operating speed - roughness relation for single lane roads (Eq 2.15/2.16 "
                                        "cover two and intermediate lane).", "capacity_basis"))
    elif b == "hill":
        if inp.road_type != TWO:
            out.append(_e("hill_type", "Eq 2.13/2.14 are for two lane hill roads.", "capacity_basis"))
        elif inp.gradient is None or inp.curvature is None:
            out.append(_e("hill_inputs", "Gradient (%) and curvature (deg/km) are required.", "gradient"))
        else:
            lo, hi, cu = (registry.get(i).value for i in ("R2-14a", "R2-14b", "R2-14c"))
            if not (lo <= inp.gradient <= hi and inp.curvature > cu):
                out.append(_w("hill_range", f"Eq 2.13 was derived for gradients {lo:g}-{hi:g} % and curvature above "
                                            f"{cu:g} deg/km.", "gradient", registry.get("R2-12").source.cite()))
    elif b == "given" and (inp.base_capacity is None or not inp.base_capacity > 0):
        out.append(_e("base_capacity", "Base capacity (PCU/h) is required.", "base_capacity"))
    if inp.paved_shoulder and inp.road_type != TWO:
        out.append(_e("paved_shoulder_type", "Table 2.7 paved-shoulder factors are for two lane roads only.",
                      "paved_shoulder"))
    if inp.paved_shoulder < 0:
        out.append(_e("paved_shoulder", "Paved shoulder width must not be negative.", "paved_shoulder"))
    if inp.aadt_pcu is not None and (inp.road_type != TWO or not inp.aadt_pcu > 0):
        out.append(_e("aadt_pcu", "Daily service volumes (Table 2.9) are for two lane roads; AADT must be positive.",
                      "aadt_pcu"))
    if inp.site_pcu:
        out.append(_w("site_specific", "Site PCU values replace Table 2.4 for: " + ", ".join(sorted(inp.site_pcu))
                      + ".", "site_pcu"))
    return out
