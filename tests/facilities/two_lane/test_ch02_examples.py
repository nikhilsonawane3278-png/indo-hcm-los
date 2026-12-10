"""Chapter 2 worked examples (Sec. 2.12): intermediate values and the final LOS, with errata noted."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.two_lane import analyze
from indo_hcm.engine.facilities.two_lane.calculate import interpolated_pcu
from indo_hcm.engine.facilities.two_lane.policy import Chapter2Policy
from indo_hcm.services import examples_ch02 as ex

TABLE_2_12 = {"SC": 1.00, "BC": 1.29, "BUS": 2.80, "TW": 0.31, "AUTO": 1.18, "LCV": 2.52, "TAT": 3.35, "MAT": 5.22,
              "TT": 6.3}


@pytest.mark.parametrize("cls", sorted(TABLE_2_12))
def test_example_2_12_1_pcu(cls):
    share = ex.EX_VOLUMES[cls] / sum(ex.EX_VOLUMES.values()) * 100
    assert interpolated_pcu(cls, share, "TL")[0] == pytest.approx(TABLE_2_12[cls], abs=0.011)


def test_example_2_12_2_method_1():
    v = analyze(ex.example_2()).values
    assert v["q"] == pytest.approx(785, abs=1)  # printed 785 (MAT cell misprinted 59, E2-10)
    assert v["nf"] == pytest.approx(580, abs=1)
    assert v["nfpc"] == pytest.approx(0.197, abs=0.001)  # printed 0.19
    assert v["los"] == "B"


def test_example_2_12_2_method_2():
    v = analyze(ex.example_2(), Chapter2Policy(flow_method="se")).values
    assert v["se"] == pytest.approx(1.486, abs=0.001)
    assert v["q"] == pytest.approx(903, abs=1)
    assert v["nf"] == pytest.approx(661, abs=1)
    assert v["los"] == "B"


@pytest.mark.parametrize("section,speed,capacity", [("I", 60.5, 1593), ("II", 54.0, 1442), ("III", 54.0, 1439),
                                                    ("IV", 54.5, 1453), ("V", 47.1, 1278)])
def test_example_2_12_3_hill(section, speed, capacity):
    r = analyze(ex.example_3(section))
    steps = {s.step_id: s.result for s in r.trace.steps}
    assert steps["T4a"] == pytest.approx(speed, abs=0.1)
    assert steps["T4"] == pytest.approx(capacity, abs=2.5)  # printed 1-2 PCU/h low (E2-12)
