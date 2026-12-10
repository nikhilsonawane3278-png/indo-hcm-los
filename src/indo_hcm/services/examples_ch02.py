"""Chapter 2 worked examples (Sec. 2.12) as engine inputs: used by the validation tests and as presets."""

from __future__ import annotations

from indo_hcm.engine.facilities.two_lane.inputs import TwoLaneInput

EX_VOLUMES = dict(SC=118, BC=38, TW=286, AUTO=38, LCV=29, BUS=19, TAT=43, MAT=17, TT=20)  # Table 2.11, 608 veh/h
EX_BASE_CAPACITY = 2946  # Example 2.12.2 (no operating speed given, E2-09)
HILL_SECTIONS = {"I": (2.3, 226), "II": (3.6, 381), "III": (4.7, 307), "IV": (5.1, 256), "V": (6.8, 421)}  # Table 2.14


def example_2(**kw) -> TwoLaneInput:
    return TwoLaneInput("Indo-HCM 2017 Example 2.12.2 (two lane, plain, 608 veh/h)", volumes=dict(EX_VOLUMES),
                        capacity_basis="given", base_capacity=EX_BASE_CAPACITY, **kw)


def example_3(section: str = "I", **kw) -> TwoLaneInput:
    g, c = HILL_SECTIONS[section]
    return TwoLaneInput(f"Indo-HCM 2017 Example 2.12.3 (hill road section {section})", volumes=dict(EX_VOLUMES),
                        capacity_basis="hill", gradient=g, curvature=c, **kw)


PRESETS = {
    "2.12.2": ("Example 2.12.1/2.12.2 (two lane, PCU by composition, NFPC LOS)", example_2),
    "2.12.3": ("Example 2.12.3 (hill road section I; traffic of Table 2.11 added for LOS)", example_3),
}
