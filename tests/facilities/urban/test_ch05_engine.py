"""Chapter 5 engine behaviour beyond the printed examples."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.urban import analyze
from indo_hcm.engine.facilities.urban.inputs import UrbanRoadInput
from indo_hcm.engine.facilities.urban.policy import Chapter5Policy
from indo_hcm.engine.validation import CalculationError, InputError
from indo_hcm.refdata import ch05_registry as reg


def _pcu(q, **kw):
    return analyze(UrbanRoadInput("t", flow_input="pcu", flow_pcu=q, **kw))


@pytest.mark.parametrize("speed,printed", [(55, 1317), (60, 1417), (65, 1518), (70, 1619), (75, 1719)])
def test_eq_5_4_reproduces_table_5_5(speed, printed):
    r = _pcu(1000, capacity_basis="operating_speed", operating_speed=speed)
    assert r.values["c0"] / 2 == pytest.approx(printed, abs=0.5)


def test_operating_speed_limits():
    with pytest.raises(InputError):
        _pcu(1000, capacity_basis="operating_speed", operating_speed=85)
    assert any(i.code == "operating_speed_table" for i in
               _pcu(1000, capacity_basis="operating_speed", operating_speed=45).issues)
    with pytest.raises(InputError):
        _pcu(1000, road_type="TWO_LANE_UNDIVIDED", capacity_basis="operating_speed", operating_speed=60)


@pytest.mark.parametrize("kw,factor", [
    (dict(parking="long_term", parking_value=10), 0.70), (dict(parking="long_term", parking_value=25), 0.65),
    (dict(parking="long_term", parking_value=60), 0.40), (dict(parking="short_term", parking_value=500), 0.65),
    (dict(parking="short_term", parking_value=501), 0.40), (dict(bus_stop="bus_bay", buses_per_hour=30), 0.90),
    (dict(bus_stop="bus_bay", buses_per_hour=31), 0.80), (dict(access_movements=199), 0.90),
    (dict(access_movements=200), 0.80), (dict(access_movements=600), 0.70)])
def test_friction_factors(kw, factor):
    assert _pcu(1000, **kw).values["c"] == pytest.approx(2700 * factor)


def test_combined_factors():
    r = _pcu(1000, parking="long_term", parking_value=30, bus_stop="kerbside", buses_per_hour=10, access_movements=300)
    assert r.values["c"] == pytest.approx(2700 * 0.65 * 0.80 * 0.80)


def test_undivided_uses_table_5_6_and_eq_5_3():
    r = analyze(UrbanRoadInput("t", "TWO_LANE_UNDIVIDED", volumes={"CAR": 1000, "TW": 400}),
                Chapter5Policy(flow_method="se"))
    assert r.values["c"] == 2400
    assert any(s.reference == "Eq 5.3" for s in r.trace.steps)
    assert any(s.reference == "Table 5.6" for s in r.trace.steps)


def test_missing_pcu_fallback_and_error():
    inp = UrbanRoadInput("t", "TEN_LANE_DIVIDED", volumes={"CAR": 1000, "TT": 10, "CYCLE": 10})
    r = analyze(inp)
    assert r.values["q"] == pytest.approx(1000 + 10 * 5.40 + 10 * 0.42)
    assert {i.code for i in r.issues} >= {"pcu_fallback"}
    with pytest.raises(CalculationError):
        analyze(inp, Chapter5Policy(missing_pcu="error"))
    with pytest.raises(CalculationError):  # MAT has no undivided PCU anywhere
        analyze(UrbanRoadInput("t", "TWO_LANE_UNDIVIDED", volumes={"CAR": 100, "MAT": 5}))
    ok = analyze(UrbanRoadInput("t", "TWO_LANE_UNDIVIDED", volumes={"CAR": 100, "MAT": 5}, site_pcu={"MAT": 5}))
    assert ok.values["q"] == 125


def test_cycle_rickshaw_two_lane_uses_table_5_2():
    r = analyze(UrbanRoadInput("t", "TWO_LANE_UNDIVIDED", volumes={"CAR": 100, "CYR": 10}))
    assert r.values["q"] == pytest.approx(118)
    assert any("E5-06" in i.errata for i in r.issues)


@pytest.mark.parametrize("pffs,los", [(90, "A"), (80, "B"), (60, "C"), (50, "D"), (30, "E"), (10, "F"), (83.5, "B"),
                                      (84, "B")])
def test_ffs_los_divided(pffs, los):
    r = _pcu(500, stream_speed=pffs, ffs=100)
    assert r.values["los_ffs"] == los
    assert analyze(UrbanRoadInput("t", flow_input="pcu", flow_pcu=500, stream_speed=pffs, ffs=100),
                   Chapter5Policy(los_measure="ffs")).los == los


def test_worse_of():
    r = analyze(UrbanRoadInput("t", flow_input="pcu", flow_pcu=500, stream_speed=30, ffs=100),
                Chapter5Policy(los_measure="worse_of"))
    assert r.values["los_vc"] == "B" and r.values["los_ffs"] == "E" and r.los == "E"


@pytest.mark.parametrize("vc,los", [(0.10, "A"), (0.15, "B"), (0.455, "C"), (0.80, "D"), (0.95, "E"), (1.05, "F")])
def test_vc_los_divided(vc, los):
    assert _pcu(2700 * vc).los == los


def test_design_beyond_ten_lane():
    r = analyze(UrbanRoadInput("t", analysis="design", flow_input="pcu", flow_pcu=8000))
    assert r.values["road_type"] is None and any(i.code == "beyond_ten_lane" for i in r.issues)


def test_sources_and_dsv_share():
    for t in ("R5-10a", "R5-10b", "R5-10c", "R5-10d", "R5-10e"):
        cap = "R5-08" + t[-1]
        assert reg.get(t).value / reg.get(cap).value == pytest.approx(0.70)
