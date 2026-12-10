"""Chapter 7 engine behaviour beyond the printed examples."""

from __future__ import annotations

import math

import pytest

from indo_hcm.engine.facilities.roundabout import analyze
from indo_hcm.engine.facilities.roundabout.inputs import RoundaboutInput
from indo_hcm.engine.facilities.roundabout.policy import Chapter7Policy
from indo_hcm.engine.validation import InputError


def _pcu(d=45, qe=(500, 500, 500, 500), qc=(500, 500, 500, 500), veh=1500, **kw):
    f = {f"qe_{i + 1}": x for i, x in enumerate(qe)} | {f"qc_{i + 1}": x for i, x in enumerate(qc)}
    return analyze(RoundaboutInput("t", diameter=d, flow_input="pcu", approach_veh=veh, **f, **kw))


@pytest.mark.parametrize("d,a,b", [(25, 2384, 0.00035), (30, 2384, 0.00035), (35, 2571, 0.00032), (45, 2903, 0.00029),
                                   (70, 2975, 0.00028)])
def test_table_7_6_by_diameter(d, a, b):
    v = _pcu(d).values
    assert v["a"] == a and v["b"] == b and v["cap"][1] == pytest.approx(a * math.exp(-b * 500))


def test_field_critical_gap():
    v = _pcu(critical_gap=2.0).values
    assert v["a"] == pytest.approx(3600 / 1.5) and v["b"] == pytest.approx((2.0 - 0.75) / 3600)


@pytest.mark.parametrize("d", [20, 75])
def test_diameter_out_of_scope(d):
    with pytest.raises(InputError):
        _pcu(d)


def test_entry_over_capacity_gives_f():
    r = _pcu(qe=(3000, 100, 100, 100), veh=1000)
    assert r.values["los_delay"] == "A" and r.los == "F"


@pytest.mark.parametrize("veh,los", [(1500, "A"), (2000, "B"), (2500, "B"), (3000, "C"), (3500, "D"), (4300, "E"),
                                     (4500, "F")])
def test_delay_los(veh, los):
    # 0.8 e^(0.001 x): 3.59, 5.91 (5/6 gap), 9.75, 16.07, 26.5, 58.9, 72.0 s
    assert _pcu(veh=veh).values["los_delay"] == los


def test_gap_in_table_7_7():
    # delay 5.5 s lies in the 5/6 gap; A is printed '< 5' (strict), so only B can hold it under either setting
    x = math.log(5.5 / 0.8) / 0.001
    assert _pcu(veh=x).los == "B"
    # 17.5 s is inside C; 20.5 s lies in the 20/21 gap, C is '< 20' (strict) -> D
    assert _pcu(veh=math.log(20.5 / 0.8) / 0.001).los == "D"
    assert analyze(RoundaboutInput("t", diameter=45, flow_input="pcu", approach_veh=x,
                                   **{f"q{k}_{i}": 500 for k in "ec" for i in (1, 2, 3, 4)}),
                   Chapter7Policy(los_boundary="better")).los == "B"


def test_two_lane_warning():
    assert any(i.code == "approach_lanes" for i in _pcu(approach_lanes=1).issues)
