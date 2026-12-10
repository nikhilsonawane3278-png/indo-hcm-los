"""Chapter 3 inputs and validation. E = error (blocks), W = warning (printed on results)."""

from __future__ import annotations

from dataclasses import dataclass, field

from indo_hcm.engine.facilities.multilane.policy import Chapter3Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import ch03_registry as registry
from indo_hcm.refdata.ch03_multilane import CLASSES, SIX, VARIANTS

TERRAINS = ("plain", "rolling")
ANALYSES = ("operational", "planning")
FLOW_INPUTS = ("classified", "pcu")
LOS_LETTERS = ("A", "B", "C", "D", "E")
BASE_IDS = tuple(f"R3-01{c}" for c in "abcdefghij")

FIELD_HELP = {
    "vos_base": "Operating speed of a base section (85th percentile speed of standard cars at headways of 8 s or "
                "more; Annexure 3A says 10 s, E3-09). For a new facility the design speed may be used (Sec. 3.9.1).",
    "sms": "Space mean speed of the traffic stream in the analysis period (km/h), used for density (Eq. 3.16).",
    "paved_shoulder": "Actual paved shoulder width (m). PSW = actual - 1.5 m (Eq. 3.13-3.15 legend).",
    "median": "Median width (m). Four-lane: >= 2.50 m uses Eq. 3.13, < 2.50 m Eq. 3.14 (E3-01).",
    "volumes": "Directional hourly volume by class (veh/h). Mini bus has no Chapter 3 PCU (E3-12); NMT are "
               "outside the chapter's scope (Sec. 3.1.1).",
}


@dataclass(frozen=True)
class MultilaneInput:
    name: str
    highway_type: str
    terrain: str = "plain"
    analysis: str = "operational"
    flow_input: str = "classified"
    volumes: dict[str, float] = field(default_factory=dict)
    flow_pcu: float | None = None
    aadt: float | None = None
    k_factor: float | None = None
    d_factor: float | None = None
    composition: dict[str, float] = field(default_factory=dict)  # percent of AADT by class (planning)
    sms: float | None = None
    vos_base: float = 0.0
    iri: float = 0.0
    gradient: float = 0.0
    curvature: float = 0.0
    paved_shoulder: float | None = None  # None: base condition assumed (warning)
    unpaved_shoulder: float | None = None
    median: float | None = None
    target_los: str = "B"
    site_pcu: dict[str, float] = field(default_factory=dict)
    location: str = ""
    notes: str = ""


def _e(code, msg, fld="", src=""):
    return Issue("E", code, msg, "segment", fld, src)


def _w(code, msg, fld="", src="", errata=()):
    return Issue("W", code, msg, "segment", fld, src, tuple(errata))


def validate(inp: MultilaneInput, policy: Chapter3Policy) -> list[Issue]:
    out: list[Issue] = []
    scope = registry.get("R3-02a").source.cite()
    if inp.highway_type not in VARIANTS:
        out.append(_e("highway_type", f"Highway type must be one of {VARIANTS}.", "highway_type", scope))
    if inp.terrain not in TERRAINS:
        out.append(_e("terrain", "Chapter 3 covers plain and rolling terrain only (Sec. 3.1.1).", "terrain", scope))
    if inp.analysis not in ANALYSES:
        out.append(_e("analysis", f"Analysis must be one of {ANALYSES}.", "analysis"))
    if inp.flow_input not in FLOW_INPUTS:
        out.append(_e("flow_input", f"Flow input must be one of {FLOW_INPUTS}.", "flow_input"))
    for k, v in inp.volumes.items():
        if k not in CLASSES:
            out.append(_e("vehicle_class", f"Vehicle class {k!r} has no Chapter 3 PCU (Table 3.4).", "volumes"))
        elif v < 0:
            out.append(_e("volume_negative", f"Volume of {k} is negative.", "volumes"))
    for k in inp.site_pcu:
        if k not in CLASSES:
            out.append(_e("site_pcu_key", f"Site PCU given for unknown class {k!r}.", "site_pcu"))
        elif not inp.site_pcu[k] > 0:
            out.append(_e("site_pcu_value", f"Site PCU for {k} must be positive.", "site_pcu"))
    if inp.analysis == "planning":
        for f, lo, hi in (("aadt", 0, None), ("k_factor", 0, 1), ("d_factor", 0, 1)):
            v = getattr(inp, f)
            if v is None or not v > lo or (hi is not None and v > hi):
                rng = f"between 0 and {hi} (a fraction)" if hi else "positive"
                out.append(_e(f, f"{f} must be {rng}.", f))
        bad = [k for k in inp.composition if k not in CLASSES]
        if bad:
            out.append(_e("vehicle_class", f"Unknown class(es) in composition: {bad}.", "composition"))
        total = sum(inp.composition.values())
        if abs(total - 100) > 1:
            out.append(_e("composition_total", f"Composition must add to 100 % within 1 % (it adds to {total:g} %).",
                          "composition"))
        if any(v < 0 for v in inp.composition.values()):
            out.append(_e("volume_negative", "A composition share is negative.", "composition"))
        if inp.target_los not in LOS_LETTERS:
            out.append(_e("target_los", "Target LOS must be A to E.", "target_los"))
    elif inp.flow_input == "pcu":
        if inp.flow_pcu is None or not inp.flow_pcu > 0:
            out.append(_e("flow_pcu", "Flow in PCU/h/direction must be positive.", "flow_pcu"))
    elif not sum(v for v in inp.volumes.values() if v > 0) > 0:
        out.append(_e("volumes_missing", "No traffic volume given.", "volumes"))
    if not inp.vos_base > 0:
        out.append(_e("vos_base", "Operating speed must be positive.", "vos_base"))
    if inp.sms is not None and not inp.sms > 0:
        out.append(_e("sms", "Space mean speed must be positive.", "sms"))
    for f in ("iri", "curvature", "paved_shoulder", "unpaved_shoulder", "median"):
        if getattr(inp, f) is not None and getattr(inp, f) < 0:
            out.append(_e(f, f"{f} cannot be negative.", f))
    if inp.gradient < 0:
        out.append(_w("gradient_negative", "Gradient is negative; Eq. 3.11/3.12 are applied as printed (a downgrade "
                                           "then raises the operating speed).", "gradient"))
    if inp.sms is None and inp.analysis == "operational":
        out.append(_w("sms_missing", "No space mean speed: density cannot be computed, so LOS is taken from v/c "
                                     "(Sec. 3.10 recommends density).", "sms"))
    if inp.site_pcu:
        out.append(_w("site_specific", "Site PCU values replace the Table 3.4 medians for: "
                      + ", ".join(sorted(inp.site_pcu)) + ".", "site_pcu"))
    missing = [f for f in ("paved_shoulder", "unpaved_shoulder", "median") if getattr(inp, f) is None
               and not (f == "median" and inp.highway_type == SIX)]
    if missing:
        out.append(_w("cross_section_assumed", "Not given, base conditions assumed (Sec. 3.3): " + ", ".join(missing)
                      + " (paved 1.5 m, no unpaved shoulder, median 2.5 m).", "paved_shoulder",
                      registry.get("R3-01d").source.cite()))
    if inp.highway_type == SIX and inp.median is not None and inp.median < registry.get("R3-19").value:
        out.append(_w("median_six", "Median below 2.5 m on a six-lane road: Eq. 3.15 has no median term "
                                    "(Sec. 3.9.2).", "median"))
    return out
