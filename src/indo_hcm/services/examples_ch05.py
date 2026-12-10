"""Chapter 5 worked examples (Sec. 5.5) as engine inputs: used by the validation tests and as presets."""

from __future__ import annotations

from indo_hcm.engine.facilities.urban.inputs import UrbanRoadInput

EX1 = dict(TW=1441, AUTO=379, CAR=1985, MB=44, BUS=56, LCV=15, TAT=42, CYCLE=21, CYR=21)


def example_1(section: str = "A", **kw) -> UrbanRoadInput:
    friction = dict(bus_stop="kerbside", buses_per_hour=56) if section == "B" else {}
    return UrbanRoadInput(f"Indo-HCM 2017 Example 5.5.1 (six-lane divided, section {section})", "SIX_LANE_DIVIDED",
                          volumes=dict(EX1), **friction, **kw)


def example_2(**kw) -> UrbanRoadInput:
    return UrbanRoadInput("Indo-HCM 2017 Example 5.5.2 (eight-lane divided)", "EIGHT_LANE_DIVIDED",
                          volumes=dict(TW=2640, AUTO=858, CAR=2239, MB=11, BUS=81, LCV=120, TAT=10, MAT=12, TT=16), **kw)


def example_3(**kw) -> UrbanRoadInput:
    return UrbanRoadInput("Indo-HCM 2017 Example 5.5.3 (road width for a new corridor)", analysis="design",
                          volumes=dict(TW=900, AUTO=140, CAR=810, MB=18, BUS=68, LCV=180, TAT=15), growth_rate=6,
                          years=5, **kw)


def example_4(**kw) -> UrbanRoadInput:
    return UrbanRoadInput("Indo-HCM 2017 Example 5.5.4 (four-lane divided, spare flow for LOS C)", "FOUR_LANE_DIVIDED",
                          volumes=dict(TW=369, AUTO=168, CAR=236, BUS=58, MB=20, LCV=78, TAT=25, MAT=75, TT=2, CYCLE=25,
                                       CYR=12), **kw)


def example_1b(**kw) -> UrbanRoadInput:
    return example_1("B", **kw)


PRESETS = {
    "5.5.1A": ("Example 5.5.1 section A (six-lane, no friction)", example_1),
    "5.5.1B": ("Example 5.5.1 section B (kerbside bus stop, 56 buses/h)", example_1b),
    "5.5.2": ("Example 5.5.2 (eight-lane divided)", example_2),
    "5.5.3": ("Example 5.5.3 (design: road width after 5 years at 6 %)", example_3),
    "5.5.4": ("Example 5.5.4 (four-lane, spare flow for LOS C)", example_4),
}
