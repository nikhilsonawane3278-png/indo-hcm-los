"""Band lookup (Tables 6.5, 6.7, 6.8): printed signs respected; S6 and S8 decide only unsigned edges and gaps."""

from __future__ import annotations

import pytest

from indo_hcm.engine.common.lookup import find_band
from indo_hcm.engine.facilities.signalized.calculate import classify_los
from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.refdata import ch06_signalized as ch06

DELAY = ch06.LOS_BY_DELAY.bands
VC = ch06.LOS_BY_VC.bands
FIS = ch06.INITIAL_SURGE.bands


@pytest.mark.parametrize("d,worse,better", [
    (0, "A", "A"), (19.99, "A", "A"),
    (20, "B", "A"), (40, "C", "B"), (65, "D", "C"), (95, "E", "D"),   # unsigned shared edges
    (20.01, "B", "B"), (64.9, "C", "C"),
    (130, "E", "E"),          # F is printed '> 130': 130 can only be E
    (130.01, "F", "F"), (500, "F", "F"),
])
def test_table_6_7_every_boundary(d, worse, better):
    assert find_band(d, DELAY, "later").band.label == worse
    assert find_band(d, DELAY, "earlier").band.label == better


@pytest.mark.parametrize("x,worse,better", [
    (0.0, "A", "A"), (0.449, "A", "A"),
    (0.45, "B", "B"), (0.455, "B", "B"),   # A is printed '< 0.45': excluded by its sign
    (0.46, "B", "B"), (0.75, "B", "B"),
    (0.755, "C", "B"), (0.955, "D", "C"), (1.055, "E", "D"),   # gaps
    (0.76, "C", "C"), (1.05, "D", "D"), (1.10, "E", "E"),       # F is '> 1.10'
    (1.1001, "F", "F"),
])
def test_table_6_8_every_boundary_and_gap(x, worse, better):
    assert find_band(x, VC, "later").band.label == worse
    assert find_band(x, VC, "earlier").band.label == better


@pytest.mark.parametrize("G,upper,lower", [
    (0, "<15", "<15"), (14.99, "<15", "<15"), (15, "15-30", "15-30"),
    (30, "30-45", "15-30"), (45, "45-60", "30-45"), (60, "60-75", "45-60"),
    (75, "75-90", "60-75"), (90, "90-120", "75-90"),
    (120, "90-120", "90-120"), (120.01, ">120", ">120"),
])
def test_table_6_5_every_band_edge(G, upper, lower):
    assert find_band(G, FIS, "later").band.label == upper
    assert find_band(G, FIS, "earlier").band.label == lower


def test_find_band_how_is_reported():
    assert find_band(10, DELAY, "later").how == "inside"
    assert find_band(20, DELAY, "later").how == "shared edge"
    assert find_band(0.755, VC, "later").how == "gap"


def test_find_band_rejects_unknown_preference():
    with pytest.raises(ValueError):
        find_band(10, DELAY, "middle")


@pytest.mark.parametrize("rule,expected", [("worse", "B"), ("better", "A")])
def test_classify_los_records_s6_and_e6_11(trace, rule, expected):
    got = classify_los(trace, "B22", "g", 20.0, "R6-14", Chapter6Policy(los_boundary=rule), "LOS")
    step = trace.steps[-1]
    assert got == expected
    assert ("S6", f"los_boundary={rule}") in step.settings
    assert "E6-11" in step.errata
    assert any("(S6)" in n for n in step.notes)


def test_classify_los_vc_is_labelled_guide(trace):
    classify_los(trace, "B23", "g", 0.5, "R6-15", Chapter6Policy(), "LOS v/c", guide=True)
    assert any("as a guide" in n for n in trace.steps[-1].notes)
