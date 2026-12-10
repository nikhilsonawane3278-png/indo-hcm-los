"""Chapter 3 worked examples (Sec. 3.12) as engine inputs: used by the validation tests and as presets."""

from __future__ import annotations

from indo_hcm.engine.facilities.multilane.inputs import MultilaneInput

FOUR, SIX = "FOUR_LANE_DIVIDED", "SIX_LANE_DIVIDED"
EX1_PCU = {"BC": 1.5, "TW": 0.3, "AUTO": 1.3}  # Example 3.12.1 Method 2 factors that differ from Table 3.4 (E3-11)
EX2_PCU = {"TW": 0.3}  # Example 3.12.2 Method 2 (E3-11)


def example_1(**kw) -> MultilaneInput:
    return MultilaneInput("Indo-HCM 2017 Example 3.12.1 (NH-45 Chennai - Villupuram)", FOUR,
                          volumes=dict(SC=431, BC=256, TW=282, LCV=49, TAT=24, MAT=61, AUTO=86, BUS=61), sms=40,
                          vos_base=100, iri=3.6, gradient=1.4, curvature=172.5, paved_shoulder=0.5,
                          unpaved_shoulder=0, median=1.5, **kw)


def example_2(**kw) -> MultilaneInput:
    return MultilaneInput("Indo-HCM 2017 Example 3.12.2 (Mumbai - Ahmedabad)", SIX,
                          volumes=dict(SC=247, BC=333, TW=261, LCV=261, TAT=174, MAT=58, AUTO=29, BUS=87), sms=63,
                          vos_base=100, iri=0, paved_shoulder=1.5, unpaved_shoulder=0, **kw)


def example_3(highway_type: str = SIX) -> MultilaneInput:
    return MultilaneInput("Indo-HCM 2017 Example 3.12.3 (Krishnagar - Beharampore, planning)", highway_type,
                          analysis="planning", aadt=20000, k_factor=0.08, d_factor=0.6,
                          composition=dict(SC=28, BC=20, TW=10, LCV=12, TAT=10, MAT=7, AUTO=3, BUS=10), vos_base=100,
                          target_los="B")


def example_4(after: bool = False) -> MultilaneInput:
    if after:
        return MultilaneInput("Indo-HCM 2017 Example 3.12.4 (after widening to six lanes)", SIX, flow_input="pcu",
                              flow_pcu=1600, sms=80, vos_base=100)
    return MultilaneInput("Indo-HCM 2017 Example 3.12.4 (existing four lanes)", FOUR, flow_input="pcu",
                          flow_pcu=1600, sms=50, vos_base=80)


PRESETS = {
    "3.12.1": ("Example 3.12.1 (four lane, non-base, operational)", example_1),
    "3.12.2": ("Example 3.12.2 (six lane, base, operational)", example_2),
    "3.12.3": ("Example 3.12.3 (planning a new facility, six lane trial)", example_3),
    "3.12.4": ("Example 3.12.4 (widening: existing four lane)", example_4),
}
