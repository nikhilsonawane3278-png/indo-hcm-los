"""Chapter 10 inputs and validation (field travel-time data)."""

from __future__ import annotations

from dataclasses import dataclass

from indo_hcm.engine.facilities.reliability.policy import Chapter10Policy
from indo_hcm.engine.validation import Issue
from indo_hcm.refdata.ch10_reliability import CORRIDORS, LOS_TABLES

PRIVATE = ("private_tt", "private_ttr")
FIELD_HELP = {
    "los_table": "Which Chapter 10 LOS table applies (vehicle type and corridor study).",
    "length_km": "Length of the surveyed segment (km); percentiles are divided by it (Example 10.17.2).",
    "samples": "Segment travel times in minutes, one period per line, e.g. '9-10 AM: 7.52, 6.53, 3.95'.",
    "free_flow": "Free-flow travel time of the whole segment (minutes); needed for PTI.",
    "summary": "Summary statistics of the segment travel time (minutes); leave blank what was not measured.",
}


@dataclass(frozen=True)
class ReliabilityInput:
    name: str
    los_table: str = "private_ttr"
    corridor: str = "INTERRUPTED"
    length_km: float | None = None
    data_mode: str = "samples"
    samples: str = ""
    avg: float | None = None
    sd: float | None = None
    t10: float | None = None
    t90: float | None = None
    t95: float | None = None
    free_flow: float | None = None
    location: str = ""
    notes: str = ""


def parse_periods(text: str) -> list[tuple[str, list[float]]]:
    """'label: v1, v2' lines (label optional) -> [(label, [values])]. Raises ValueError on a bad number."""
    out = []
    for i, line in enumerate(x for x in text.splitlines() if x.strip()):
        label, _, vals = line.rpartition(":")
        values = [float(v) for v in vals.replace(";", ",").split(",") if v.strip()]
        out.append((label.strip() or f"Period {i + 1}", values))
    return out


def _e(code, msg, fld=""):
    return Issue("E", code, msg, "reliability", fld)


def validate(inp: ReliabilityInput, policy: Chapter10Policy) -> list[Issue]:
    out: list[Issue] = []
    if inp.los_table not in LOS_TABLES:
        return [_e("los_table", "Choose a Chapter 10 LOS table.", "los_table")]
    if inp.los_table in PRIVATE and inp.corridor not in CORRIDORS:
        out.append(_e("corridor", "Choose the corridor type of Tables 10.1-10.3.", "corridor"))
    if inp.length_km is None or not inp.length_km > 0:
        out.append(_e("length_km", "Segment length must be positive.", "length_km"))
    if inp.free_flow is not None and not inp.free_flow > 0:
        out.append(_e("free_flow", "Free-flow travel time must be positive.", "free_flow"))
    if inp.data_mode == "samples":
        try:
            periods = parse_periods(inp.samples)
        except ValueError:
            return out + [_e("samples", "Travel times must be numbers separated by commas.", "samples")]
        if not periods:
            out.append(_e("samples", "Enter at least one period of travel-time samples (field data; the chapter "
                                     "has no predictive model).", "samples"))
        for label, vals in periods:
            if len(vals) < 2:
                out.append(_e("samples", f"{label}: at least two travel times are needed.", "samples"))
            if any(v <= 0 for v in vals):
                out.append(_e("samples", f"{label}: travel times must be positive.", "samples"))
    elif inp.data_mode == "summary":
        given = {k: getattr(inp, k) for k in ("avg", "sd", "t10", "t90", "t95")}
        if all(v is None for v in given.values()):
            out.append(_e("summary", "Enter the measured travel-time statistics.", "avg"))
        for k, v in given.items():
            if v is not None and (v < 0 or (k != "sd" and v == 0)):
                out.append(_e("summary", f"{k} must be positive.", k))
        if inp.t10 is not None and inp.t90 is not None and inp.t10 > inp.t90:
            out.append(_e("summary", "T10 cannot exceed T90.", "t10"))
        if inp.t90 is not None and inp.t95 is not None and inp.t90 > inp.t95:
            out.append(_e("summary", "T90 cannot exceed T95.", "t90"))
    else:
        out.append(_e("data_mode", "Data must be samples or summary statistics.", "data_mode"))
    return out
