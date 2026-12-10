"""Chapter 9 worked examples (Sec. 9.9) as engine inputs: used by the validation tests and as presets."""

from __future__ import annotations

from indo_hcm.engine.facilities.pedestrian.inputs import PedestrianInput

EX3_RATINGS = (4, 3, 4, 3, 2, 3, 2, 4, 4, 3)
EX4_RATINGS = (1, 2, 1, 1, 2, 1, 2, 2, 2, 1)


def _ratings(b):
    return {f"rating_{i + 1}": x for i, x in enumerate(b)}


def example_1(**kw) -> PedestrianInput:
    base = dict(land_use="TERMINAL", width=2.5, edge_left="GUARDRAIL", edge_right="GUARDRAIL", peak_count=1000,
                period_min=15)
    return PedestrianInput("Indo-HCM 2017 Example Problem 9.9.1 (terminal footpath)", **(base | kw))


def example_1_growth(**kw) -> PedestrianInput:
    return example_1(growth_rate=3, years=1, **kw)


def example_2(**kw) -> PedestrianInput:
    base = dict(land_use="TERMINAL", footpath_task="design", width=2.0, edge_left="WALL", edge_right="GUARDRAIL",
                peak_count=1800, period_min=15, target_los="C", design_rate=30)
    return PedestrianInput("Indo-HCM 2017 Example Problem 9.9.2 (widening for LOS C)", **(base | kw))


def example_3(**kw) -> PedestrianInput:
    base = dict(land_use="RESIDENTIAL", footpath_task="qos", weight_land_use="COMMERCIAL", **_ratings(EX3_RATINGS))
    return PedestrianInput("Indo-HCM 2017 Example Problem 9.9.3 (Walkability Index)", **(base | kw))


def example_4(**kw) -> PedestrianInput:
    base = dict(land_use="TERMINAL", footpath_task="plos_qos", width=3.0, edge_left="KERB_BIDIRECTIONAL",
                edge_right="KERB_BIDIRECTIONAL", peak_count=1100, period_min=15, **_ratings(EX4_RATINGS))
    return PedestrianInput("Indo-HCM 2017 Example Problem 9.9.4 (PLOS and QOS)", **(base | kw))


def crosswalk_field(**kw) -> PedestrianInput:
    """Illustrative field-data entry (not a manual example): observed delays at a midblock crosswalk."""
    base = dict(facility_type="crosswalk", delays="4, 9, 15, 22, 31, 12, 8, 18")
    return PedestrianInput("Crosswalk, field delays (illustrative data, not from the manual)", **(base | kw))


PRESETS = {"9.9.1": ("Example Problem 1 (terminal footpath, 2.5 m)", example_1),
           "9.9.1g": ("Example Problem 1, after 3 % growth for one year", example_1_growth),
           "9.9.2": ("Example Problem 2 (widening for LOS C)", example_2),
           "9.9.3": ("Example Problem 3 (Walkability Index)", example_3),
           "9.9.4": ("Example Problem 4 (PLOS and QOS)", example_4),
           "crosswalk": ("Crosswalk with field delays (illustrative)", crosswalk_field)}
