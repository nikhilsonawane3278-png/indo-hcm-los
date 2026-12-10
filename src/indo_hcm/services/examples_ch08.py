"""Worked-example presets: Indo-HCM 2017 Examples 8.6.1 and 8.6.2 (Chapter 8).

Counts are typed from Tables 8.10 (p. 8-14) and 8.15 (p. 8-17). These are the inputs validated
in Step D (tests/facilities/unsignalized/test_ch08_manual_examples.py imports them from here), so
"Load worked example" in the app loads the validated case.

Both examples count an 'All Heavy Vehicles' class at 2.34 PCU, which is not in Table 8.3 (E8-04).
To reproduce them the preset enters those vehicles as 2/3-axle HCV (TAT) and gives TAT a
site-specific PCU of 2.34 (Annexure 8B route), so the substitution is visible in every trace
and report. This convention is for the worked examples only.
"""

from __future__ import annotations

from indo_hcm.engine.facilities.unsignalized.inputs import UnsignalizedInput
from indo_hcm.engine.facilities.unsignalized.policy import Chapter8Policy

CLASSES = ("TW", "AUTO", "SC", "BC", "LCV", "TAT")  # printed columns; 'All Heavy Vehicles' entered as TAT
EXAMPLE_HV_PCU = {"TAT": 2.34}  # E8-04, examples only
EXAMPLE_POLICY = Chapter8Policy()  # approved defaults

EX1_COUNTS = {  # Table 8.10
    1: (307, 30, 250, 60, 23, 34),
    2: (1297, 150, 1684, 364, 83, 73),
    5: (1298, 113, 2022, 529, 101, 107),
    6: (732, 100, 780, 266, 93, 66),
    7: (602, 110, 691, 179, 60, 71),
    9: (163, 20, 102, 31, 9, 25),
}
EX2_COUNTS = {  # Table 8.15
    1: (60, 34, 37, 7, 28, 20),
    2: (340, 27, 617, 102, 82, 99),
    3: (107, 39, 59, 34, 49, 34),
    4: (60, 32, 182, 49, 27, 23),
    5: (225, 17, 511, 151, 73, 111),
    6: (107, 39, 124, 61, 11, 39),
    7: (36, 32, 78, 8, 21, 21),
    8: (76, 9, 266, 34, 18, 19),
    9: (22, 4, 49, 18, 25, 13),
    10: (115, 11, 52, 15, 32, 16),
    11: (38, 29, 219, 67, 29, 4),
    12: (213, 18, 77, 32, 16, 1),
}


def _vols(counts):
    return {m: dict(zip(CLASSES, row)) for m, row in counts.items()}


def example_1() -> UnsignalizedInput:
    """Example 8.6.1: three-legged, four-lane divided (Table 8.10, titled 'Four-Legged', E8-01)."""
    return UnsignalizedInput(
        name="Indo-HCM 2017 Example 8.6.1", legs=3, major_configuration="FOUR_LANE_DIVIDED",
        volumes=_vols(EX1_COUNTS), site_pcu=dict(EXAMPLE_HV_PCU),
        location="Faridabad - Gurgaon Toll Road, Haryana",
        notes="All Heavy Vehicles entered as TAT at 2.34 PCU to reproduce the example (E8-04).")


def example_2() -> UnsignalizedInput:
    """Example 8.6.2: four-legged, four-lane divided (Table 8.15)."""
    return UnsignalizedInput(
        name="Indo-HCM 2017 Example 8.6.2", legs=4, major_configuration="FOUR_LANE_DIVIDED",
        volumes=_vols(EX2_COUNTS), site_pcu=dict(EXAMPLE_HV_PCU),
        location="Sector 1, Noida, Uttar Pradesh",
        notes="All Heavy Vehicles entered as TAT at 2.34 PCU to reproduce the example (E8-04).")


PRESETS = {
    "8.6.1": ("Example 8.6.1 (three-legged, four-lane divided)", example_1),
    "8.6.2": ("Example 8.6.2 (four-legged, four-lane divided)", example_2),
}
