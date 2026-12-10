"""Chapter 9 engine: settings, boundaries, field-data entry and validation."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.pedestrian import analyze
from indo_hcm.engine.facilities.pedestrian.inputs import PedestrianInput as P
from indo_hcm.engine.facilities.pedestrian.inputs import validate
from indo_hcm.engine.facilities.pedestrian.policy import APPROVED_DEFAULT, Chapter9Policy
from indo_hcm.engine.validation import CalculationError, InputError
from indo_hcm.services import examples_ch09 as ex


def _foot(lu, qp, **kw):
    return P("t", land_use=lu, width=1.0, peak_count=qp * 15, period_min=15, **kw)


@pytest.mark.parametrize("d,worse,better", [(3, "A", "A"), (5, "B", "A"), (7, "B", "B"), (10.5, "C", "B"),
                                            (25.5, "D", "C"), (80, "E", "E"), (80.5, "F", "F")])
def test_crosswalk_bands(d, worse, better):
    inp = P("c", facility_type="crosswalk", avg_delay=d)
    assert analyze(inp).los == worse
    assert analyze(inp, Chapter9Policy(los_boundary="better")).los == better


def test_crosswalk_delay_list_average():
    r = analyze(ex.crosswalk_field())
    assert r.values["n"] == 8 and r.values["avg_delay"] == pytest.approx(14.875) and r.los == "C"
    assert "E9-01" in r.trace.errata_cited()


def test_crosswalk_needs_field_data():
    with pytest.raises(InputError):
        analyze(P("c", facility_type="crosswalk"))
    assert any(i.code == "delays" for i in validate(P("c", facility_type="crosswalk", delays="4, x"),
                                                    APPROVED_DEFAULT))


def test_commercial_overlap_follows_setting():
    assert analyze(_foot("COMMERCIAL", 45)).los == "E"
    assert analyze(_foot("COMMERCIAL", 45), Chapter9Policy(los_boundary="better")).los == "D"
    assert analyze(_foot("COMMERCIAL", 35)).los == "D"


def test_footpath_edges_and_f():
    assert analyze(_foot("TERMINAL", 78)).los == "E"
    r = analyze(_foot("TERMINAL", 78.1))
    assert r.los == "F" and "E9-02" in r.trace.errata_cited()


@pytest.mark.parametrize("degree,shy", [("middle", 0.6), ("low", 0.4), ("high", 0.8)])
def test_shy_degree(degree, shy):
    inp = P("t", land_use="TERMINAL", width=3, edge_left="KERB_BIDIRECTIONAL", edge_right="KERB_BIDIRECTIONAL",
            peak_count=100, period_min=15)
    assert analyze(inp, Chapter9Policy(shy_degree=degree)).values["shy_total"] == pytest.approx(shy)


def test_extra_shy_and_negative_width():
    v = analyze(P("t", land_use="TERMINAL", width=3, extra_shy=1.1, peak_count=100, period_min=15)).values
    assert v["we"] == pytest.approx(1.9)
    with pytest.raises(CalculationError):
        analyze(P("t", land_use="TERMINAL", width=1, edge_left="SIGNAL_POLES", edge_right="LIGHT_POLE",
                  peak_count=100, period_min=15))


def test_design_default_rate_is_band_upper():
    v = analyze(ex.example_2(design_rate=None)).values
    assert v["design_rate"] == 32 and v["we_req"] == pytest.approx(1800 / (15 * 32))


def test_design_widening_not_negative():
    v = analyze(ex.example_2(peak_count=100)).values
    assert v["widening"] == 0


def test_design_target_worse_than_c_warns():
    assert any(i.code == "target_los" and i.severity == "W"
               for i in validate(ex.example_2(target_los="D"), APPROVED_DEFAULT))


def test_stairway_flow_governs_by_default():
    inp = P("s", facility_type="stairway", width=2, peak_count=600, period_min=10, speed=30)
    r = analyze(inp)
    assert r.values["qp"] == 30 and r.values["space"] == pytest.approx(1.0)
    assert r.values["measures"] == {"flow": "C", "speed": "D", "space": "C"} and r.los == "C"
    assert analyze(inp, Chapter9Policy(stair_fob_measure="worse_of")).los == "D"


def test_fob_bands():
    def los(qp, speed=None, pol=APPROVED_DEFAULT):
        return analyze(P("f", facility_type="fob", width=1, peak_count=qp * 15, period_min=15, speed=speed), pol)
    assert [los(q).los for q in (12, 12.5, 52, 53)] == ["A", "B", "E", "F"]
    r = los(20, 30)
    assert r.headline["PLOS by speed"] == "F"
    assert los(20, 30, Chapter9Policy(stair_fob_measure="worse_of")).los == "F"


def test_fob_space_overlap():
    pol = Chapter9Policy(stair_fob_measure="worse_of")
    r = analyze(P("f", facility_type="fob", width=1, peak_count=15 * 12, period_min=15, speed=12 * 4.895), pol)
    assert r.headline["PLOS by space"] == "B"
    r = analyze(P("f", facility_type="fob", width=1, peak_count=15 * 12, period_min=15, speed=12 * 4.895),
                Chapter9Policy(stair_fob_measure="worse_of", los_boundary="better"))
    assert r.headline["PLOS by space"] == "A"


def test_qos_bands():
    def wi(b):
        return analyze(P("q", land_use="TERMINAL", footpath_task="qos", **{f"rating_{i}": b for i in range(1, 11)}))
    assert [wi(b).los for b in (1, 2, 3, 4, 5)] == ["E", "E", "D", "C", "B"]  # 22.27 per point: QOS A unreachable


def test_ratings_validated():
    issues = validate(ex.example_3(rating_5=6), APPROVED_DEFAULT)
    assert any(i.field == "rating_5" for i in issues)
    assert any(i.field == "rating_1" for i in validate(ex.example_3(rating_1=None), APPROVED_DEFAULT))


def test_input_errors():
    bad = [P("x", width=0, peak_count=10, period_min=15), P("x", width=2, period_min=15),
           P("x", width=2, peak_count=10, period_min=0), P("x", width=2, peak_count=10, period_min=15, edge_left="X"),
           P("x", facility_type="bridge"), P("x", land_use="SCHOOL", width=2, peak_count=10, period_min=15)]
    for inp in bad:
        with pytest.raises(InputError):
            analyze(inp)


def test_trace_is_complete():
    r = analyze(ex.example_4())
    ids = [s.step_id for s in r.trace.steps]
    assert ids == ["P1", "P3", "P4", "W1", "W2"]
    assert all(s.source for s in r.trace.steps)
