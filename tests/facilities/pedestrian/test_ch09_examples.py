"""Chapter 9 example problems (Sec. 9.9): intermediate values and final LOS/QOS, with errata noted."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.pedestrian import analyze
from indo_hcm.services import examples_ch09 as ex


def test_example_1():
    v = analyze(ex.example_1()).values
    assert v["shy_total"] == pytest.approx(1.0) and v["we"] == pytest.approx(1.5)  # 2 x 0.5 (middle of 0.4-0.6)
    assert v["qp"] == pytest.approx(44.44, abs=0.005) and v["los"] == "D"


def test_example_1_growth():
    v = analyze(ex.example_1_growth()).values
    assert v["count"] == pytest.approx(1030) and v["qp"] == pytest.approx(45.78, abs=0.005) and v["los"] == "D"


def test_example_2():
    v = analyze(ex.example_2()).values
    assert v["we"] == pytest.approx(1.0) and v["qp"] == pytest.approx(120) and v["los"] == "F"
    assert v["we_req"] == pytest.approx(4.0) and v["total_req"] == pytest.approx(5.0)
    assert v["widening"] == pytest.approx(3.0)


def test_example_3_commercial_weights_as_printed():
    r = analyze(ex.example_3())
    assert r.values["wi"] == pytest.approx(98.71, abs=0.005) and r.los == "C"
    assert "E9-06" in r.trace.errata_cited()


def test_example_3_with_residential_weights_differs():
    v = analyze(ex.example_3(weight_land_use="")).values
    assert v["weights"] == "RESIDENTIAL" and v["wi"] == pytest.approx(85.0, abs=0.005) and v["qos"] == "C"


def test_example_4():
    v = analyze(ex.example_4()).values
    assert v["we"] == pytest.approx(2.4) and v["qp"] == pytest.approx(30.56, abs=0.005) and v["los_flow"] == "C"
    assert v["wi"] == pytest.approx(32.42, abs=0.005) and v["qos"] == "E"  # printed 2.18 x 2 as 1.36 (E9-07)
