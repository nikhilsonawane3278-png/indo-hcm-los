"""Chapter 10 illustrative examples (Sec. 10.17) as engine inputs: used by the validation tests and as presets."""

from __future__ import annotations

from indo_hcm.engine.facilities.reliability.inputs import ReliabilityInput

# Example 10.17.2 travel-time samples (minutes, 2 km segment), p. 10-15
EX2_SAMPLES = """9 AM to 10 AM: 7.52, 6.53, 3.95, 9.62, 3.67, 5.68, 4.83
10 AM to 11 AM: 7.07, 4.63, 4.58, 5.03
11 AM to 12 PM: 6.07, 6.07, 6.48
12 PM to 1 PM: 4.18, 9.22, 4.55, 4.37, 6.18, 6.37, 6.37, 2.22
1 PM to 2 PM: 4.30, 6.10, 5.75, 5.88, 7.12, 5.73
2 PM to 3 PM: 6.17, 6.82, 6.20, 7.63, 6.50, 6.13"""
EX2_PERIODS = ("9 AM to 10 AM", "10 AM to 11 AM", "11 AM to 12 PM", "12 PM to 1 PM", "1 PM to 2 PM", "2 PM to 3 PM")


def example_2(**kw) -> ReliabilityInput:
    base = dict(los_table="private_ttr", corridor="INTERRUPTED", length_km=2, samples=EX2_SAMPLES, free_flow=2.4)
    return ReliabilityInput("Indo-HCM 2017 Example 10.17.2 (car, 2 km interrupted four-lane road)", **(base | kw))


def example_1_pti(**kw) -> ReliabilityInput:
    """Example 10.17.1, PTI part: free-flow 1 min/km, 95th percentile 2 min/km (PTI 2.00)."""
    base = dict(los_table="private_ttr", corridor="INTERRUPTED", length_km=1, data_mode="summary", t95=2.0,
                free_flow=1.0)
    return ReliabilityInput("Indo-HCM 2017 Example 10.17.1 (PTI 2.00)", **(base | kw))


def example_1_bti(**kw) -> ReliabilityInput:
    """Example 10.17.1, BTI part: average 2 min/km, buffer index 0.80 -> 95th percentile 3.6 min/km."""
    base = dict(los_table="private_ttr", corridor="INTERRUPTED", length_km=1, data_mode="summary", avg=2.0, t95=3.6)
    return ReliabilityInput("Indo-HCM 2017 Example 10.17.1 (BTI 0.80)", **(base | kw))


PRESETS = {"10.17.2": ("Example 10.17.2 (car, six one-hour periods)", example_2),
           "10.17.1a": ("Example 10.17.1, planning time index", example_1_pti),
           "10.17.1b": ("Example 10.17.1, buffer time index", example_1_bti)}
