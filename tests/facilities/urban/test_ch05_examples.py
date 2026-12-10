"""Chapter 5 worked examples (Sec. 5.5): intermediate values and the final LOS, with errata noted."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.urban import analyze
from indo_hcm.engine.facilities.urban.policy import Chapter5Policy
from indo_hcm.services import examples_ch05 as ex

SE = Chapter5Policy(flow_method="se")


def test_example_5_5_1_method_2_section_a():
    v = analyze(ex.example_1(), SE).values
    assert v["se"] == pytest.approx(0.756, abs=0.001)  # printed 0.755
    assert v["q"] == pytest.approx(3027.0, abs=0.1)  # printed 3023 (0.755 x 4004)
    assert v["c"] == 4200
    assert v["vc"] == pytest.approx(0.72, abs=0.005) and v["los"] == "C"


def test_example_5_5_1_method_2_section_b():
    v = analyze(ex.example_1("B"), SE).values
    assert v["factors"]["FBS"] == 0.60 and v["c"] == pytest.approx(2520)
    assert v["vc"] > 1 and v["los"] == "F"


def test_example_5_5_1_method_1_flow():
    v = analyze(ex.example_1()).values
    assert v["q"] == pytest.approx(3205.62)  # printed 3153: manual arithmetic error (E5-08)
    assert v["vc"] == pytest.approx(0.763, abs=0.001) and v["los"] == "D"  # printed C uses the Se flow


def test_example_5_5_2():
    v = analyze(ex.example_2()).values
    assert v["q"] == pytest.approx(4582.12)  # printed 5228: 12 x 5.90 printed 710 (E5-10)
    assert v["c"] == 6800
    assert v["vc"] == pytest.approx(0.674, abs=0.001)
    assert v["los"] == "C"  # printed D follows from the arithmetic error (E5-10)


def test_example_5_5_3():
    r = analyze(ex.example_3())
    assert r.values["q"] == pytest.approx(1970.96)  # printed 1971
    assert r.values["v"] == pytest.approx(2637.6, abs=0.1)  # printed 2638
    assert r.values["road_type"] == "SIX_LANE_DIVIDED"


def test_example_5_5_4():
    v = analyze(ex.example_4()).values
    assert v["q"] == pytest.approx(1453.73)  # printed 1459 with MB 2.29 / LCV 2.28 (E5-12)
    assert v["dsv"] == pytest.approx(1890)
    assert v["spare"] == pytest.approx(436.27)  # printed 433
