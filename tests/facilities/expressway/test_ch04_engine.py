"""Chapter 4 engine behaviour beyond the printed examples."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.expressway import analyze
from indo_hcm.engine.facilities.expressway.inputs import ExpresswayInput
from indo_hcm.engine.facilities.expressway.policy import Chapter4Policy
from indo_hcm.engine.validation import InputError
from indo_hcm.services import examples_ch04 as ex


def _pcu(q, **kw):
    return analyze(ExpresswayInput("t", flow_input="pcu", flow_pcu=q, **kw))


@pytest.mark.parametrize("area,lanes,cap", [("INTERURBAN", 2, 5000), ("INTERURBAN", 3, 7500), ("URBAN", 4, 9200),
                                            ("INTERURBAN", 4, 10000), ("URBAN", 3, 6900)])
def test_capacity_by_carriageway(area, lanes, cap):
    assert _pcu(1000, area=area, lanes=lanes).values["c"] == cap


def test_six_lane_grade_uses_table_4_6():
    assert _pcu(1000, lanes=3, grade="upgrade_3_5").values["c"] == 5245
    assert _pcu(1000, lanes=3, grade="downgrade_3_5").values["c"] == 7370


def test_four_lane_grade_uses_text_percent_with_warning():
    r = _pcu(1000, lanes=2, grade="upgrade_3_5")
    assert r.values["c"] == pytest.approx(3500)
    assert any(i.code == "grade_text_rule" for i in r.issues)
    assert _pcu(1000, lanes=2, grade="downgrade_3_5").values["c"] == pytest.approx(4850)


def test_other_width_uses_vc_only():
    r = analyze(ExpresswayInput("t", flow_input="pcu", flow_pcu=6000, lanes=4, sms=80))
    assert r.values["los_density"] is None and r.values["vc"] == pytest.approx(0.6) and r.los == "C"
    assert any(i.code == "other_carriageway" for i in r.issues)


def test_no_sms_gives_vc_los():
    r = _pcu(4800)
    assert r.values["density"] is None and r.los == "E"


def test_over_capacity_is_f():
    assert _pcu(5200).los == "F"


def test_vc_measure_setting():
    r = analyze(ex.example_1(), Chapter4Policy(los_measure="vc"))
    assert r.los == "D"


def test_better_boundary_setting():
    assert analyze(ex.example_1(), Chapter4Policy(los_measure="vc", los_boundary="better")).los == "C"


@pytest.mark.parametrize("vols,code", [({"SC": 100, "TW": 10}, "prohibited_class"), ({}, "volumes_missing")])
def test_input_errors(vols, code):
    with pytest.raises(InputError) as e:
        analyze(ExpresswayInput("t", volumes=vols))
    assert code in {i.code for i in e.value.issues}


def test_vc_rule_low_flow_uses_upper_limits():
    r = analyze(ExpresswayInput("t", volumes={"SC": 500, "BUS": 100}), Chapter4Policy(flow_method="pcu",
                                                                                     pcu_values="vc_rule"))
    assert r.values["q"] == pytest.approx(500 + 100 * 6.1)


def test_trace_steps_cite_chapter_4():
    r = analyze(ex.example_1())
    ids = [s.step_id for s in r.trace.steps]
    assert ids == ["X1", "X5", "X3", "X4", "X6", "X7", "X8", "X9", "X10"]
    assert all("Indo-HCM" in s.source or "4-" in s.source for s in r.trace.steps)


def test_urban_se_used_for_urban_grade():
    r = analyze(ExpresswayInput("t", area="URBAN", lanes=4, grade="upgrade_3_5",
                                volumes={"SC": 2000, "TW": 1000, "AUTO": 200, "BUS": 100}, sms=60))
    assert any(s.reference == "Eq 4.11" for s in r.trace.steps)
