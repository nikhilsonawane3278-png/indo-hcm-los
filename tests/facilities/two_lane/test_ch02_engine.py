"""Chapter 2 engine behaviour beyond the printed examples."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.two_lane import analyze
from indo_hcm.engine.facilities.two_lane.inputs import TwoLaneInput
from indo_hcm.engine.facilities.two_lane.policy import Chapter2Policy
from indo_hcm.engine.validation import CalculationError, InputError


def _q(q, **kw):
    kw.setdefault("operating_speed", 80)
    return analyze(TwoLaneInput("t", flow_input="pcu", flow_pcu=q, **kw))


@pytest.mark.parametrize("road,vos,cap", [("TWO_LANE", 80, 3114), ("INTERMEDIATE_LANE", 75, 2060),
                                          ("SINGLE_LANE", 50, 807)])
def test_base_capacity_equations(road, vos, cap):
    assert _q(100, road_type=road, operating_speed=vos).values["c0"] == pytest.approx(cap)


def test_factors_multiply_and_interpolate():
    r = _q(1000, width=7.1, paved_shoulder=1.25, split=65)
    f = r.values["factors"]
    assert f["fw"] == pytest.approx(1.025) and f["fps"] == pytest.approx(1.275) and f["fds"] == pytest.approx(0.951)
    assert r.values["c"] == pytest.approx(3114 * 1.025 * 1.275 * 0.951)
    lower = analyze(TwoLaneInput("t", flow_input="pcu", flow_pcu=1000, operating_speed=80, width=7.1),
                    Chapter2Policy(factor_interpolation="lower_point"))
    assert lower.values["factors"]["fw"] == 1.0


def test_factor_outside_table_stops():
    with pytest.raises(CalculationError):
        _q(1000, width=8.0)
    with pytest.raises(CalculationError):
        _q(1000, split=40)


def test_roughness_capacity_has_no_fps():
    r = _q(1000, capacity_basis="roughness", iri=3, paved_shoulder=1.5)
    assert r.values["c0"] == pytest.approx(5082 - 275 * 3) and r.values["factors"]["fps"] == 1
    assert _q(1000, capacity_basis="roughness", iri=3).values["c0"] == pytest.approx(3677 - 203 * 3)


def test_vos_from_iri():
    r = _q(1000, capacity_basis="operating_speed_from_iri", iri=2)
    assert r.values["c0"] == pytest.approx(394 + 34 * (104 - 6.8 * 2))


def test_single_lane_uses_vc():
    r = _q(400, road_type="SINGLE_LANE", operating_speed=50)
    assert r.values["nf"] is None and r.los == "C"  # 400/807 = 0.496


def test_nfpc_capacity_setting():
    a = _q(1500, width=6.5)
    b = analyze(TwoLaneInput("t", flow_input="pcu", flow_pcu=1500, operating_speed=80, width=6.5),
                Chapter2Policy(nfpc_capacity="base"))
    assert a.values["nfpc"] > b.values["nfpc"]


def test_daily_service_volume_and_upgrade_warning():
    r = _q(1000, aadt_pcu=12000)
    assert r.values["los_daily"] == "B" and any(i.code == "upgrade" for i in r.issues)


def test_se_single_lane_adds_mat_and_nmt():
    r = analyze(TwoLaneInput("t", "SINGLE_LANE", volumes={"SC": 100, "TW": 100, "MAT": 5, "CY": 10},
                             operating_speed=50), Chapter2Policy(flow_method="se"))
    assert any(i.code == "se_missing_type" for i in r.issues)


def test_input_errors():
    with pytest.raises(InputError):
        analyze(TwoLaneInput("t", volumes={"MB": 10}, operating_speed=80))
    with pytest.raises(InputError):
        analyze(TwoLaneInput("t", "SINGLE_LANE", flow_input="pcu", flow_pcu=100, paved_shoulder=1.0,
                             operating_speed=50))
    with pytest.raises(InputError):
        analyze(TwoLaneInput("t", flow_input="pcu", flow_pcu=100, capacity_basis="hill"))
