"""Chapter 3 worked examples (Sec. 3.12): every printed intermediate value, with tolerances that the
printed rounding explains, and the errata that explain the differences."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.multilane import analyze
from indo_hcm.engine.facilities.multilane.policy import Chapter3Policy
from indo_hcm.services import examples_ch03 as ex

PCU = Chapter3Policy(flow_method="pcu")


def test_example_1_method_1():
    r = analyze(ex.example_1())
    v = r.values
    assert v["vos_adj"] == pytest.approx(77.065)  # printed 77 km/h
    assert v["c"] == pytest.approx(3851.95)  # printed 3850 at 77 km/h
    assert v["c"] - 3850 == pytest.approx(30 * 0.065)  # the only difference is the rounded VOS
    assert v["cadj"] == pytest.approx(3663.95)  # printed 3662 (Eq 3.14, PSW = -1)
    assert v["se"] == pytest.approx(1.64, abs=0.01)  # printed 1.64; proportions rounded in print (E3-14)
    assert v["q"] == pytest.approx(2050, abs=10)  # printed 2050
    assert v["density"] == pytest.approx(51, abs=0.5)  # printed 51
    assert v["vc"] == pytest.approx(0.56, abs=0.005)  # printed 0.56
    assert v["los_density"] == v["los_vc"] == v["los"] == "D"  # printed D and D
    steps = {s.step_id: s for s in r.trace.steps}
    assert steps["M8"].reference == "Eq 3.14" and steps["M6"].reference == "Eq 3.11"
    assert "E3-02" in steps["M6"].errata


def test_example_1_se_with_printed_proportions_gives_printed_value():
    p = dict(BC=0.20, TW=0.23, LCV=0.04, TAT=0.02, MAT=0.05, AUTO=0.07, BUS=0.05)
    se = 1 + 0.6 * p["BC"] - 1.5 * p["TW"] + 2.6 * p["LCV"] + 3.6 * p["TAT"] + 6.4 * p["MAT"] + 1.2 * p["AUTO"] \
        + 4.8 * p["BUS"] + 59.8 / 1250
    assert round(se, 2) == 1.64  # E3-14: the print uses whole-percent proportions


def test_example_1_method_2_with_the_examples_pcu_factors():
    r = analyze(ex.example_1(site_pcu=ex.EX1_PCU), PCU)
    assert r.values["q"] == pytest.approx(1976.5)  # printed 1978 (row values rounded before adding)
    assert r.values["density"] == pytest.approx(1978 / 40, abs=0.05)  # printed "50" for 1978/40 = 49.45 (E3-15)
    assert r.values["vc"] == pytest.approx(0.54, abs=0.005)
    assert r.values["los"] == "D"  # printed D
    assert "site_specific" in {i.code for i in r.issues}


def test_example_1_method_2_with_table_3_4_medians():
    r = analyze(ex.example_1(), PCU)
    assert r.values["q"] == pytest.approx(1983.3) and r.values["los"] == "D"  # E3-11: medians differ, LOS same


def test_example_2_method_1():
    r = analyze(ex.example_2())
    v = r.values
    assert v["cadj"] == v["c"] == 6790  # printed 6790, base conditions
    assert v["se"] == pytest.approx(2.62, abs=0.005)  # printed 2.62
    assert v["q"] == pytest.approx(3800, abs=5)  # printed 3799 / 3800
    assert v["density"] == pytest.approx(60.3, abs=0.1)  # printed 63 from 3800/60 (E3-04): stated SMS is 63
    assert v["vc"] == pytest.approx(0.56, abs=0.005)  # printed 0.56
    assert (v["los_density"], v["los_vc"], v["los"]) == ("C", "D", "C")  # printed C (density), D (v/c), final C
    assert 6790 - v["q"] == pytest.approx(2990, abs=5)  # printed additional traffic 2990


def test_example_2_method_2():
    r = analyze(ex.example_2(site_pcu=ex.EX2_PCU), PCU)
    assert r.values["q"] == pytest.approx(3565.3)  # printed 3566 (rows rounded: 333 x 1.5 = 500)
    assert r.values["vc"] == pytest.approx(0.53, abs=0.005) and r.values["los"] == "C"  # printed 0.53, C


def test_example_3_planning_six_then_four_lane():
    six = analyze(ex.example_3()).values
    assert six["ddhv"] == 960  # printed 960
    assert six["se"] == pytest.approx(2.93, abs=0.005) and six["q"] == pytest.approx(2813, abs=5)
    assert six["target_sv"] == pytest.approx(2037) and six["ratio"] == pytest.approx(1.4, abs=0.02)
    four = analyze(ex.example_3(ex.FOUR)).values
    assert four["se"] == pytest.approx(2.67, abs=0.005) and four["q"] == pytest.approx(2563, abs=5)
    assert four["cadj"] == 4540 and four["target_sv"] == pytest.approx(1362)  # printed 4540, 1362
    assert four["ratio"] == pytest.approx(1.88, abs=0.01)  # printed 1.88
    assert four["meets_target"] is False  # E3-06: v/c 0.56 is LOS D, not B


def test_example_4_widening():
    before, after = analyze(ex.example_4()).values, analyze(ex.example_4(after=True)).values
    assert before["density"] == 32 and before["los"] == "C"  # printed 32, C (Table 3.7 cited, E3-05)
    assert after["density"] == 20 and after["los"] == "A"  # printed 20, A
    assert after["cadj"] == 6790 and after["service_volumes"]["B"] == pytest.approx(2037)  # printed 2037 ~ 2040
    assert after["service_volumes"]["B"] - 1600 == pytest.approx(437)  # printed 440 from 2040
