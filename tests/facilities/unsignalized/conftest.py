from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.unsignalized.inputs import UnsignalizedInput

ALL_MET = {f"R8-28{c}": True for c in "abcdefg"}

# A four-legged count set (veh/h). Values are test data, not from the manual.
VOLS = {
    1: {"TW": 60, "AUTO": 34, "SC": 37, "BC": 7, "LCV": 28, "TAT": 20},
    2: {"TW": 340, "AUTO": 27, "SC": 617, "BC": 102, "LCV": 82, "TAT": 99},
    3: {"SC": 59, "LCV": 49},
    4: {"SC": 182, "LCV": 27, "TAT": 23},
    5: {"TW": 225, "SC": 511, "LCV": 73, "TAT": 110},
    6: {"SC": 124, "LCV": 11},
    7: {"SC": 78, "LCV": 21, "TAT": 21},
    8: {"SC": 266, "LCV": 18, "TAT": 19},
    9: {"SC": 49},
    10: {"SC": 52, "LCV": 32, "TAT": 16},
    11: {"SC": 219, "LCV": 29, "TAT": 4},
    12: {"SC": 77},
}
THREE_LEG_VOLS = {m: VOLS[m] for m in (1, 2, 5, 6, 7, 9)}


def make(**kw) -> UnsignalizedInput:
    base = dict(name="test", legs=4, major_configuration="FOUR_LANE_DIVIDED", volumes=VOLS, base_conditions=ALL_MET)
    base.update(kw)
    return UnsignalizedInput(**base)


@pytest.fixture
def four_leg():
    return make()
