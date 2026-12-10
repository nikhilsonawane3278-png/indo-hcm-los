"""Chapter 4 worked examples (Sec. 4.9): intermediate values and the final LOS, with errata noted."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.expressway import analyze
from indo_hcm.engine.facilities.expressway.policy import Chapter4Policy
from indo_hcm.services import examples_ch04 as ex


def test_example_4_9_1_method_1():
    r = analyze(ex.example_1())
    v = r.values
    # Se printed 1.84; the printed Eq 4.8 with the printed composition gives 1.805 (E4-08)
    assert v["se"] == pytest.approx(1.805, abs=0.001)
    assert v["q"] == pytest.approx(3545.1, abs=0.1)
    assert v["c"] == 5000
    assert v["density"] == pytest.approx(44.31, abs=0.01)
    assert v["vc"] == pytest.approx(0.709, abs=0.001)
    assert v["los_density"] == "C" and r.los == "C"
    assert v["los_vc"] == "D"  # 0.709 lies in the 0.70/0.71 gap: worse LOS (S4-4, E4-01)


def test_example_4_9_1_method_2_with_example_lcv_pcu():
    r = analyze(ex.example_1(site_pcu=ex.EX1_SITE_PCU), Chapter4Policy(flow_method="pcu"))
    assert r.values["q"] == pytest.approx(3498.7, abs=0.05)  # E4-11: LCV 3.15 is the example's own value
    assert r.los == "C"


def test_problem_4_9_2():
    r = analyze(ex.problem_2())
    assert r.values["lanes"] == 3 and r.values["manual_lanes"] == 3
    assert r.values["required_capacity"] == pytest.approx(6466.7, abs=0.1)


@pytest.mark.parametrize("k,d,v,lanes", [(0.08, 0.5, 4000, 3), (0.08, 0.7, 5600, 3), (0.10, 0.5, 5000, 3),
                                         (0.10, 0.7, 7000, 4)])
def test_problem_4_9_3(k, d, v, lanes):
    r = analyze(ex.problem_3(k, d))
    assert r.values["v"] == pytest.approx(v)
    assert r.values["lanes"] == lanes and r.values["manual_lanes"] == lanes
