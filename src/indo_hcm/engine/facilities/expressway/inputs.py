"""Chapter 4 inputs and validation."""

from __future__ import annotations

from dataclasses import dataclass, field

from indo_hcm.engine.facilities.expressway.policy import Chapter4Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import ch04_registry as registry
from indo_hcm.refdata.ch04_expressways import CLASSES, DOWN, INTERURBAN, LEVEL, UP, URBAN

AREAS = (INTERURBAN, URBAN)
GRADES = (LEVEL, UP, DOWN)
ANALYSES = ("operational", "design")
LOS_LETTERS = ("A", "B", "C", "D", "E")
FIELD_HELP = {
    "lanes": "Lanes in one direction (two or more, Sec. 4.3).",
    "grade": "Level (grades up to 2 %), upgrade +3.5 % or downgrade -3.5 % (Sec. 4.6.2).",
    "sms": "Space mean speed of the stream (km/h) for density.",
    "volumes": "Directional hourly volume by class (veh/h). Two-wheelers and auto rickshaws are prohibited on "
               "interurban expressways (Table 4.4).",
}


@dataclass(frozen=True)
class ExpresswayInput:
    name: str
    area: str = INTERURBAN
    lanes: int = 2
    grade: str = LEVEL
    analysis: str = "operational"
    flow_input: str = "classified"
    volumes: dict[str, float] = field(default_factory=dict)
    flow_pcu: float | None = None
    sms: float | None = None
    aadt: float | None = None  # design: PCU/day (as Problem 4.9.3)
    k_factor: float | None = None
    d_factor: float | None = None
    target_los: str = "C"
    site_pcu: dict[str, float] = field(default_factory=dict)
    location: str = ""
    notes: str = ""


def _e(code, msg, fld=""):
    return Issue("E", code, msg, "segment", fld)


def _w(code, msg, fld="", src="", errata=()):
    return Issue("W", code, msg, "segment", fld, src, tuple(errata))


def validate(inp: ExpresswayInput, policy: Chapter4Policy) -> list[Issue]:
    out: list[Issue] = []
    if inp.area not in AREAS:
        out.append(_e("area", f"Area must be one of {AREAS}.", "area"))
    if inp.grade not in GRADES:
        out.append(_e("grade", f"Grade must be one of {GRADES}.", "grade"))
    if inp.analysis not in ANALYSES:
        out.append(_e("analysis", f"Analysis must be one of {ANALYSES}.", "analysis"))
    if inp.analysis == "operational" and (not isinstance(inp.lanes, int) or inp.lanes < 2):
        out.append(_e("lanes", "An expressway has two or more lanes in each direction (Sec. 4.3).", "lanes"))
    pcu = registry.get("R4-08a" if inp.area == INTERURBAN else "R4-08b")
    for k, v in inp.volumes.items():
        if k not in CLASSES:
            out.append(_e("vehicle_class", f"Vehicle class {k!r} has no Chapter 4 PCU (Table 4.4).", "volumes"))
        elif v < 0:
            out.append(_e("volume_negative", f"Volume of {k} is negative.", "volumes"))
        elif v and pcu.get(k) is None:
            out.append(_e("prohibited_class", f"{k} is prohibited on interurban expressways (Table 4.4 '-').",
                          "volumes"))
    for k, v in inp.site_pcu.items():
        if k not in CLASSES or not v > 0:
            out.append(_e("site_pcu", f"Site PCU for {k!r} must be a positive value for a Table 4.4 class.",
                          "site_pcu"))
    if inp.analysis == "design":
        if inp.flow_input == "pcu":
            if inp.flow_pcu is None or not inp.flow_pcu > 0:
                out.append(_e("flow_pcu", "Design flow in PCU/h/direction must be positive.", "flow_pcu"))
        else:
            for f, hi in (("aadt", None), ("k_factor", 1), ("d_factor", 1)):
                v = getattr(inp, f)
                if v is None or not v > 0 or (hi is not None and v > hi):
                    out.append(_e(f, f"{f} must be positive" + (" and at most 1 (a fraction)." if hi else "."), f))
        if inp.target_los not in LOS_LETTERS:
            out.append(_e("target_los", "Target LOS must be A to E.", "target_los"))
    elif inp.flow_input == "pcu":
        if inp.flow_pcu is None or not inp.flow_pcu > 0:
            out.append(_e("flow_pcu", "Flow in PCU/h/direction must be positive.", "flow_pcu"))
    elif not sum(v for v in inp.volumes.values() if v > 0) > 0:
        out.append(_e("volumes_missing", "No traffic volume given.", "volumes"))
    if inp.sms is not None and not inp.sms > 0:
        out.append(_e("sms", "Space mean speed must be positive.", "sms"))
    if inp.analysis == "operational" and inp.sms is None:
        out.append(_w("sms_missing", "No space mean speed: LOS is taken from v/c (Sec. 4.7 uses density).", "sms"))
    if inp.site_pcu:
        out.append(_w("site_specific", "Site PCU values replace Table 4.4 for: " + ", ".join(sorted(inp.site_pcu))
                      + ".", "site_pcu"))
    if inp.area == URBAN and inp.grade != LEVEL:
        out.append(_w("urban_grade", "Chapter 4 measured grades on interurban sections only; the Sec. 4.5.2.2 "
                                     "percentages are applied and Se uses the urban Eq. 4.11 (E4-14).", "grade",
                      registry.get("R4-06a").source.cite(), ("E4-14",)))
    return out
