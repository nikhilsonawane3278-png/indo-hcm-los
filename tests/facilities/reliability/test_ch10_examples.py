"""Chapter 10 illustrative examples (Sec. 10.17): intermediate values and LOS, with errata noted."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.reliability import analyze
from indo_hcm.engine.facilities.reliability.policy import Chapter10Policy
from indo_hcm.services import examples_ch10 as ex

EXAMPLE = Chapter10Policy(pt_definition="t90_t10", pti_basis="example_10_17_2")
# printed per 2 km: T10, T90, T95; then PT (min/km), PTI, LOS
PRINTED = {"9 AM to 10 AM": (3.84, 8.36, 8.99, 2.26, 1.87, "B"), "10 AM to 11 AM": (4.6, 6.46, 6.76, 0.93, 1.41, "A"),
           "11 AM to 12 PM": (6.07, 6.4, 6.44, 0.17, 1.34, "A"), "12 PM to 1 PM": (3.59, 7.22, 8.22, 1.81, 1.71, "B"),
           "1 PM to 2 PM": (5.02, 6.61, 6.86, 0.80, 1.43, "A"), "2 PM to 3 PM": (6.15, 7.23, 7.43, 0.54, 1.55, "A")}


@pytest.mark.parametrize("period", list(PRINTED))
def test_example_10_17_2_percentiles(period):
    s = analyze(ex.example_2()).values["stats"][period]
    t10, t90, t95 = PRINTED[period][:3]
    assert (s["t10"], s["t90"], s["t95"]) == pytest.approx((t10, t90, t95), abs=0.011)


@pytest.mark.parametrize("period", list(PRINTED))
def test_example_10_17_2_with_example_conventions(period):
    v = analyze(ex.example_2(), EXAMPLE).values
    *_, pt, pti, los = PRINTED[period]
    assert v["periods"][period]["pt"] == pytest.approx(pt, abs=0.011)  # printed from rounded per-km percentiles
    assert v["periods"][period]["pti"] == pytest.approx(pti, abs=0.006)
    assert v["period_los"][period] == los


def test_example_10_17_2_with_default_definitions():
    """Sec. 10.3 / Eq 10.5 definitions (defaults) give worse LOS than printed (E10-01, E10-02)."""
    v = analyze(ex.example_2()).values
    h1 = v["periods"]["9 AM to 10 AM"]
    assert h1["pt"] == pytest.approx(8.99 / 2, abs=0.005) and h1["pti"] == pytest.approx(8.99 / 2.4, abs=0.005)
    assert v["period_los"] == dict(zip(ex.EX2_PERIODS, ("D", "C", "C", "D", "C", "C")))


def test_example_10_17_1():
    v = analyze(ex.example_1_pti()).values["periods"]["Summary"]
    assert v["pti"] == pytest.approx(2.0) and v["pt"] == pytest.approx(2.0)  # planning time 2 min/km
    pol = Chapter10Policy(measures="all")
    v = analyze(ex.example_1_bti(free_flow=2.0), pol).values["periods"]["Summary"]
    assert v["bti"] == pytest.approx(0.8) and v["bt"] == pytest.approx(1.6)  # buffer time 1.6 min/km
