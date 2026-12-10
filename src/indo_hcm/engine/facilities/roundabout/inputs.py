"""Chapter 7 inputs and validation."""

from __future__ import annotations

from dataclasses import dataclass, field

from indo_hcm.engine.facilities.roundabout.policy import Chapter7Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata import ch07_registry as registry
from indo_hcm.refdata.ch07_roundabouts import ARMS, CLASSES

FIELD_HELP = {
    "diameter": "Central-island diameter (m); the chapter covers more than 20 m up to 70 m.",
    "entry": "Classified entry flow of the arm (veh/h).",
    "circ": "Classified circulating flow in front of the arm (veh/h), the flow that conflicts with its entry.",
    "critical_gap": "Optional field critical gap (s, Annexure 7C). Follow-up time = 0.75 x critical gap.",
}


@dataclass(frozen=True)
class RoundaboutInput:
    name: str
    diameter: float = 0.0
    approach_lanes: int = 2
    flow_input: str = "classified"
    entry_1: dict[str, float] = field(default_factory=dict)
    entry_2: dict[str, float] = field(default_factory=dict)
    entry_3: dict[str, float] = field(default_factory=dict)
    entry_4: dict[str, float] = field(default_factory=dict)
    circ_1: dict[str, float] = field(default_factory=dict)
    circ_2: dict[str, float] = field(default_factory=dict)
    circ_3: dict[str, float] = field(default_factory=dict)
    circ_4: dict[str, float] = field(default_factory=dict)
    qe_1: float | None = None
    qe_2: float | None = None
    qe_3: float | None = None
    qe_4: float | None = None
    qc_1: float | None = None
    qc_2: float | None = None
    qc_3: float | None = None
    qc_4: float | None = None
    approach_veh: float | None = None
    critical_gap: float | None = None
    location: str = ""
    notes: str = ""

    def entry(self, arm: int) -> dict[str, float]:
        return getattr(self, f"entry_{arm}")

    def circ(self, arm: int) -> dict[str, float]:
        return getattr(self, f"circ_{arm}")

    def qe(self, arm: int) -> float | None:
        return getattr(self, f"qe_{arm}")

    def qc(self, arm: int) -> float | None:
        return getattr(self, f"qc_{arm}")


def _e(code, msg, fld=""):
    return Issue("E", code, msg, "roundabout", fld)


def _w(code, msg, fld="", src="", errata=()):
    return Issue("W", code, msg, "roundabout", fld, src, tuple(errata))


def validate(inp: RoundaboutInput, policy: Chapter7Policy) -> list[Issue]:
    out: list[Issue] = []
    lo, hi = registry.get("R7-02a").value, registry.get("R7-02b").value
    if not lo < inp.diameter <= hi:
        out.append(_e("diameter", f"Diameter must be above {lo:g} m and at most {hi:g} m (Table 7.4).", "diameter"))
    if inp.approach_lanes != len(ARMS) // 2:
        out.append(_w("approach_lanes", "The chapter was calibrated on two-lane approaches (Sec. 7.3.5).",
                      "approach_lanes", registry.get("R7-01").source.cite()))
    if inp.flow_input == "pcu":
        if any(x is None or x < 0 for arm in ARMS for x in (inp.qe(arm), inp.qc(arm))):
            out.append(_e("pcu_flows", "Give entry and circulating flows (PCU/h, 0 or more) for all four arms.",
                          "qe_1"))
        if inp.approach_veh is None or not inp.approach_veh > 0:
            out.append(_e("approach_veh", "Total approach flow in veh/h is needed for the delay model (Eq 7.4).",
                          "approach_veh"))
    else:
        for arm in ARMS:
            for what, d in (("entry", inp.entry(arm)), ("circ", inp.circ(arm))):
                for k, v in d.items():
                    if k not in CLASSES:
                        out.append(_e("vehicle_class", f"{what} arm {arm}: class {k!r} has no Table 7.4 PCU.",
                                      f"{what}_{arm}"))
                    elif v < 0:
                        out.append(_e("volume_negative", f"{what} arm {arm}: {k} is negative.", f"{what}_{arm}"))
        if not sum(v for arm in ARMS for v in inp.entry(arm).values() if v > 0) > 0:
            out.append(_e("volumes_missing", "No entry flow given.", "entry_1"))
    if inp.critical_gap is not None and not inp.critical_gap > 0:
        out.append(_e("critical_gap", "Critical gap must be positive.", "critical_gap"))
    return out
