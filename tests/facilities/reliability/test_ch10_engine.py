"""Chapter 10 engine: statistics, settings, tables and validation."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.reliability import analyze
from indo_hcm.engine.facilities.reliability.calculate import percentile
from indo_hcm.engine.facilities.reliability.inputs import ReliabilityInput as R
from indo_hcm.engine.facilities.reliability.inputs import parse_periods, validate
from indo_hcm.engine.facilities.reliability.policy import APPROVED_DEFAULT, Chapter10Policy
from indo_hcm.engine.validation import CalculationError, InputError


def test_percentiles():
    xs = [3.67, 3.95, 4.83, 5.68, 6.53, 7.52, 9.62]
    assert percentile(xs, 10, "linear") == pytest.approx(3.838)
    assert percentile(xs, 95, "nearest_rank") == 9.62 and percentile(xs, 10, "nearest_rank") == 3.67


def test_parse_periods():
    assert parse_periods("a: 1, 2\n\n3;4") == [("a", [1.0, 2.0]), ("Period 2", [3.0, 4.0])]


def test_sd_and_cv_brts():
    inp = R("b", los_table="brts", length_km=1, samples="2, 4")
    v = analyze(inp).values["periods"]["Period 1"]
    assert v["cv"] == pytest.approx(2 ** 0.5 / 3)
    v = analyze(inp, Chapter10Policy(sd="population")).values["periods"]["Period 1"]
    assert v["cv"] == pytest.approx(1 / 3)


def test_private_tt_seconds_per_km():
    def los(avg):
        return analyze(R("p", los_table="private_tt", corridor="INTERURBAN", length_km=1, data_mode="summary",
                         avg=avg / 60)).los
    assert [los(x) for x in (39, 40, 46, 47, 66)] == ["A", "B", "C", "C", "E"]
    assert analyze(R("p", los_table="private_tt", corridor="INTERURBAN", length_km=1, data_mode="summary",
                     avg=46 / 60), Chapter10Policy(los_boundary="better")).los == "B"


def test_by_table_pt_definition():
    base = dict(length_km=1, data_mode="summary", avg=2.0, sd=0.5, t10=1.6, t90=2.5, t95=2.9, free_flow=1.5)
    car = analyze(R("c", los_table="car_4lane", **base)).values["periods"]["Summary"]
    assert car["pt"] == pytest.approx(0.9)  # T90 - T10 for Table 10.7
    priv = analyze(R("p", los_table="private_ttr", **base)).values["periods"]["Summary"]
    assert priv["pt"] == pytest.approx(2.9)  # T95 for Table 10.2
    t95 = analyze(R("c", los_table="car_4lane", **base), Chapter10Policy(pt_definition="t95"))
    assert t95.values["periods"]["Summary"]["pt"] == pytest.approx(2.9)


def test_percent_bti_for_bus_and_gap_two_wheeler():
    r = analyze(R("b", los_table="bus", length_km=1, data_mode="summary", avg=2.0, sd=0.2, t10=1.8, t90=2.2,
                  t95=2.3, free_flow=1.2))
    v = r.values["periods"]["Summary"]
    assert v["bti"] == pytest.approx(0.15)
    assert "Buffer time index BTI 15 % -> '≤ 15' (inside) -> A" in r.trace.steps[-1].substituted
    r = analyze(R("t", los_table="two_wheeler", length_km=1, data_mode="summary", t10=1.0, t90=2.2))
    # PT 1.2 in the 1.0-1.5 gap: C is printed '> 1.5', which excludes 1.2, so B is the only admissible band
    assert r.values["period_los"]["Summary"] == "B"
    assert "E10-05" in r.trace.errata_cited()


def test_overlap_interrupted_bti():
    pol = Chapter10Policy(measures="all")
    base = dict(los_table="private_ttr", corridor="INTERRUPTED", length_km=1, data_mode="summary", avg=1.0,
                t95=1.4, free_flow=1.0)
    r = analyze(R("p", **base), pol)
    assert "Buffer time index BTI 0.4 -> '> 0.31 - 0.70' (shared edge) -> C" in r.trace.steps[-1].substituted
    assert "E10-06" in r.trace.errata_cited() and r.los == "C"


def test_recommended_measures_ignore_bt():
    base = dict(los_table="private_ttr", corridor="INTERURBAN", length_km=1, data_mode="summary", avg=0.7,
                t95=2.0, free_flow=1.9)
    assert analyze(R("p", **base)).los == "D"  # PT 120 s/km -> D, PTI 1.05 -> B
    assert analyze(R("p", **base), Chapter10Policy(measures="all")).los == "E"  # BT 78 s/km -> E


def test_missing_free_flow_warns_or_fails():
    r = analyze(R("p", los_table="private_ttr", length_km=1, data_mode="summary", t95=2.0))
    assert any(i.code == "measure_missing" for i in r.issues) and r.los == "B"  # PT 120 s/km
    with pytest.raises(CalculationError):
        analyze(R("p", los_table="private_ttr", length_km=1, data_mode="summary", avg=2.0))


def test_worst_period_governs():
    r = analyze(R("p", los_table="private_tt", corridor="INTERRUPTED", length_km=1, samples="a: 1, 1.1\nb: 4, 4.4"))
    assert r.values["period_los"] == {"a": "A", "b": "D"} and r.los == "D"
    assert r.trace.steps[-1].step_id == "T4"


@pytest.mark.parametrize("inp", [R("x", los_table="rail", length_km=1, samples="1, 2"),
                                 R("x", length_km=0, samples="1, 2"), R("x", length_km=1, samples=""),
                                 R("x", length_km=1, samples="1"), R("x", length_km=1, samples="1, a"),
                                 R("x", length_km=1, samples="1, -2"), R("x", length_km=1, data_mode="summary"),
                                 R("x", length_km=1, data_mode="summary", t10=3, t90=2),
                                 R("x", length_km=1, data_mode="summary", t90=3, t95=2),
                                 R("x", length_km=1, data_mode="table"),
                                 R("x", length_km=1, samples="1, 2", free_flow=0),
                                 R("x", length_km=1, samples="1, 2", corridor="RURAL")])
def test_input_errors(inp):
    with pytest.raises(InputError):
        analyze(inp)
    assert validate(inp, APPROVED_DEFAULT)
