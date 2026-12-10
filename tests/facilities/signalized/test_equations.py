"""Unit tests for every Chapter 6 equation, with hand-worked expected values.

Each expected value is worked by hand in the comment beside it, from the equation as
printed in Indo-HCM 2017 (page references in the step trace and refdata).
"""

from __future__ import annotations

import pytest

from indo_hcm.engine.common.flow import example_convention_volume, peak_flow_rate, to_pcu
from indo_hcm.engine.facilities.signalized import calculate as calc
from indo_hcm.engine.facilities.signalized import delay as dl
from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.engine.validation import CalculationError
from indo_hcm.refdata import registry

from .conftest import approach, group, intersection

APPROX = dict(rel=1e-9, abs=1e-9)
S2 = (("S2", "delay_capacity=movement_group"),)


# --------------------------------------------------------------------------- Eq 6.1 and PCU
def test_eq_6_1_peak_flow_rate():
    assert peak_flow_rate(900, 0.9) == pytest.approx(1000)  # 900 / 0.9
    assert peak_flow_rate(500, 1.0) == 500  # PHF = 1 leaves V unchanged


def test_example_1_convention_is_v_times_phf():
    assert example_convention_volume(935, 0.9) == pytest.approx(841.5)  # 935 x 0.9 (Table 6.9 prints 842)


def test_pcu_conversion_all_nine_classes():
    pcu = {k: e.pcu for k, e in registry.get("R6-02").by_key().items()}
    counts = {"TW": 100, "AUTO": 50, "CAR": 200, "LCV": 10, "HCV": 10, "BUS": 5, "CY": 20, "CY_RICK": 2, "ADV": 1}
    # 100x0.4 + 50x0.5 + 200x1.0 + 10x1.1 + 10x1.6 + 5x1.6 + 20x0.3 + 2x1.8 + 1x4.0
    # = 40 + 25 + 200 + 11 + 16 + 8 + 6 + 3.6 + 4 = 313.6
    assert to_pcu(counts, pcu) == pytest.approx(313.6)


def test_pcu_conversion_unknown_class_is_not_guessed():
    with pytest.raises(KeyError):
        to_pcu({"TRACTOR": 5}, {"CAR": 1.0})


# --------------------------------------------------------------------------- Eq 6.2
@pytest.mark.parametrize("w,expected", [
    (3.0, 630),      # w < 7.0
    (6.99, 630),     # just below the breakpoint
    (7.0, 720),      # 1140 - 60 x 7.0 (7.0 <= w)
    (8.5, 630),      # 1140 - 510
    (10.5, 510),     # 1140 - 630 (w <= 10.5)
    (10.51, 500),    # w > 10.5
    (14.0, 500),
])
def test_eq_6_2_unit_base_saturation_flow(trace, w, expected):
    assert calc.unit_base_saturation_flow(trace, "g", w) == pytest.approx(expected)


def test_eq_6_2_printed_discontinuities_are_kept(trace):
    # 630 just below 7 m, 720 at 7 m; 510 at 10.5 m, 500 just above
    assert calc.unit_base_saturation_flow(trace, "g", 6.999) == 630
    assert calc.unit_base_saturation_flow(trace, "g", 7.0) == 720


# --------------------------------------------------------------------------- Eq 6.4
def _fbb(trace, policy=None, **kw):
    a = approach(**kw)
    return calc.bus_blockage_factor(trace, "g", a, a.groups[0], policy or Chapter6Policy())


@pytest.mark.parametrize("w,nB,expected", [
    (7.0, 100, 11 / 14),          # (7 - 3 x (18 x 100/3600))/7 = (7 - 1.5)/7 = 5.5/7
    (7.0, 200, 4 / 7),            # (7 - 3 x 1.0)/7
    (7.0, 250, 4 / 7),            # nB limited to 200
    (10.5, 100, 9 / 10.5),        # (10.5 - 1.5)/10.5
    (7.0, 45, (7 - 0.675) / 7),   # Example 1 WB: 3 x 18 x 45/3600 = 0.675 -> 0.90357
])
def test_eq_6_4_bus_blockage(trace, w, nB, expected):
    got = _fbb(trace, width=w, bus_stop_within_75m=True, buses_per_hour=nB)
    assert got == pytest.approx(expected, **APPROX)
    assert got <= 1  # Table 6.6 requirement


@pytest.mark.parametrize("kw,why", [
    (dict(bus_stop_within_75m=False, buses_per_hour=100), "No bus stop"),
    (dict(bus_stop_within_75m=True, bus_bay=True, buses_per_hour=100), "bus bay"),
    (dict(bus_stop_within_75m=True, buses_hinder_discharge=False, buses_per_hour=100), "do not hinder"),
    (dict(bus_stop_within_75m=True, buses_per_hour=0), "nB = 0"),
])
def test_eq_6_4_factor_is_one_when_table_6_6_says_so(trace, kw, why):
    assert _fbb(trace, **kw) == 1.0
    assert why in trace.steps[-1].substituted


def test_eq_6_4_uses_approach_width_not_group_width(trace):
    # Approach 10.5 m, group 7 m: fbb must use 10.5 (Eq. 6.4 legend; confirmed by Nikhil)
    a = approach(width=10.5, groups=(group(width=7.0),), bus_stop_within_75m=True, buses_per_hour=100)
    assert calc.bus_blockage_factor(trace, "g", a, a.groups[0], Chapter6Policy()) == pytest.approx(9 / 10.5)


def test_eq_6_4_group_flag_false_gives_one(trace):
    a = approach(groups=(group(id="A", movements=("L", "T"), width=4.0, bus_blockage_applies=False),
                         group(id="B", movements=("R",), width=3.0, bus_blockage_applies=True)),
                 bus_stop_within_75m=True, buses_per_hour=100)
    assert calc.bus_blockage_factor(trace, "g", a, a.groups[0], Chapter6Policy()) == 1.0
    assert calc.bus_blockage_factor(trace, "g", a, a.groups[1], Chapter6Policy()) == pytest.approx(11 / 14)


# --------------------------------------------------------------------------- Eq 6.5
def _fbr(trace, policy=None, flows=None, g_kw=None, **kw):
    g = group(**(g_kw or {"width": kw.get("width", 7.0)}))
    a = approach(groups=(g,), **kw)
    return calc.right_turn_blockage_factor(trace, "g", a, g, flows or {"T": 500, "R": 50}, policy or Chapter6Policy())


@pytest.mark.parametrize("w,expected", [
    (10.5, 8 / 10.5),   # (10.5 - 2.5)/10.5 = 0.7619 (Example 2 prints 0.762)
    (7.0, 4.5 / 7),     # w = 7 qualifies under ge_7
    (9.0, 6.5 / 9),
])
def test_eq_6_5_right_turn_blockage(trace, w, expected):
    assert _fbr(trace, width=w, exclusive_right_phase=True) == pytest.approx(expected, **APPROX)


def test_eq_6_5_user_wr(trace):
    # (9 - 3)/9
    got = _fbr(trace, width=9.0, exclusive_right_phase=True, g_kw={"width": 9.0, "wr": 3.0})
    assert got == pytest.approx(6 / 9)


@pytest.mark.parametrize("kw,flows,g_kw,text", [
    (dict(exclusive_right_phase=False), None, None, "No exclusive right-turn phase"),
    (dict(exclusive_right_phase=True, exclusive_right_lane=True), None, None, "Exclusive right-turning lane"),
    (dict(exclusive_right_phase=True), {"T": 500, "R": 0}, None, "No right-turning"),
    (dict(exclusive_right_phase=True), None, {"movements": ("R",), "width": 7.0}, "no through"),
])
def test_eq_6_5_factor_is_one_when_table_6_6_says_so(trace, kw, flows, g_kw, text):
    assert _fbr(trace, flows=flows, g_kw=g_kw, **kw) == 1.0
    assert text in trace.steps[-1].substituted


def test_eq_6_5_not_applied_below_7_m(trace):
    assert _fbr(trace, width=6.5, exclusive_right_phase=True) == 1.0
    assert "below the width" in trace.steps[-1].substituted
    assert "E6-10" in trace.steps[-1].errata


# --------------------------------------------------------------------------- Table 6.5 and Annexure 6G
def _fis(trace, policy=None, G=33.0, amber=3.0, g=30.0, **kw):
    from indo_hcm.engine.facilities.signalized.inputs import Phase
    phases = {"P1": Phase("P1", G, amber)}
    gr = group(g=g, surge_duration=kw.pop("TR", None))
    a = approach(groups=(gr,), **kw)
    return calc.initial_surge_factor(trace, "g", a, gr, phases, g, policy or Chapter6Policy())


@pytest.mark.parametrize("G,kw,expected", [
    (25, dict(anticipation_effect=True), 1.067),                                       # 15-30, anticipation
    (25, dict(flare_effect=True, surge_level="LOW"), 1.010),                           # 15-30, flare low
    (25, dict(flare_effect=True, surge_level="HIGH"), 1.023),
    (25, dict(anticipation_effect=True, flare_effect=True, surge_level="LOW"), 1.077),
    (25, dict(anticipation_effect=True, flare_effect=True, surge_level="HIGH"), 1.090),  # Example 2 WB
    (14.9, dict(anticipation_effect=True, flare_effect=True, surge_level="HIGH"), 1.180),
    (15, dict(anticipation_effect=True), 1.067),     # '< 15' excludes 15 by its printed sign
    (30, dict(anticipation_effect=True), 1.044),     # shared edge -> upper band (S8)
    (120, dict(anticipation_effect=True), 1.017),    # '> 120' excludes 120 by its printed sign
    (121, dict(anticipation_effect=True), 1.000),
])
def test_table_6_5_lookup(trace, G, kw, expected):
    assert _fis(trace, G=G, **kw) == expected


def test_fis_is_one_without_surge(trace):
    assert _fis(trace) == 1.0


def test_annexure_6g_flare_only_eq_6g6(trace):
    # 1 + (TR/TU)(SR - 1) = 1 + (2/22)(0.35) = 1.031818...
    pol = Chapter6Policy(surge_method="annexure_6g")
    got = _fis(trace, pol, g=22.0, TR=2.0, flare_effect=True, surge_ratio=1.35)
    assert got == pytest.approx(1 + 2 / 22 * 0.35)


def test_annexure_6g_both_effects_eq_6g5(trace):
    # (TU + SR x TR)/TU = (22 + 1.35 x 2)/22 = 24.7/22
    pol = Chapter6Policy(surge_method="annexure_6g")
    got = _fis(trace, pol, g=22.0, TR=2.0, anticipation_effect=True, flare_effect=True, surge_ratio=1.35)
    assert got == pytest.approx(24.7 / 22)


def test_annexure_6g_anticipation_only_uses_sr_1(trace):
    # (22 + 1 x 2)/22 = 24/22; cites E6-16
    pol = Chapter6Policy(surge_method="annexure_6g")
    got = _fis(trace, pol, g=22.0, TR=2.0, anticipation_effect=True)
    assert got == pytest.approx(24 / 22)
    assert "E6-16" in trace.steps[-1].errata


# --------------------------------------------------------------------------- Eq 6.3, 6.6, 6.7
def test_eq_6_3_saturation_flow(trace):
    # 7 x 720 x 0.9 x 0.8 x 1.05 = 5040 x 0.756 = 3810.24
    assert calc.saturation_flow(trace, "g", 7, 720, 0.9, 0.8, 1.05) == pytest.approx(3810.24)


def test_eq_6_6_capacity(trace):
    assert calc.capacity(trace, "g", 3600, 30, 120) == pytest.approx(900)  # 3600 x 30/120


def test_eq_6_7_degree_of_saturation(trace):
    assert calc.degree_of_saturation(trace, "g", 720, 900, (), ()) == pytest.approx(0.8)  # 720/900


# --------------------------------------------------------------------------- Eq 6.10, 6.11, 6.9
@pytest.mark.parametrize("X,expected", [
    (0.8, 42.1875),   # 0.50 x 120 x (0.75)^2 / (1 - 0.25 x 0.8) = 33.75/0.8
    (1.0, 45.0),      # 33.75/(1 - 0.25)
    (1.2, 45.0),      # min(X, 1) = 1
    (0.0, 33.75),     # denominator 1
])
def test_eq_6_10_uniform_delay(trace, X, expected):
    assert dl.uniform_delay(trace, "g", 120, 30, X) == pytest.approx(expected)


@pytest.mark.parametrize("X,expected", [
    (1.0, 30.0),                 # 225 x sqrt(4/(900 x 0.25)) = 225 x 2/15
    (0.8, 7.392747589718939),    # 225 x [-0.2 + sqrt(0.04 + 3.2/225)] = 225 x 0.0328566...
    (1.2, 100.72252686302012),   # 225 x [0.2 + sqrt(0.04 + 4.8/225)]
])
def test_eq_6_11_incremental_delay(trace, X, expected):
    assert dl.incremental_delay(trace, "g", X, 0.25, 900, S2, (), "") == pytest.approx(expected, **APPROX)


def test_eq_6_9_control_delay(trace):
    assert dl.control_delay(trace, "g", 42.1875, 7.5, 1.0) == pytest.approx(0.9 * 42.1875 + 8.5)  # 46.46875


# --------------------------------------------------------------------------- Eq 6.12-6.14
def test_eq_6_12_to_6_14_no_initial_queue(trace):
    t = dl.queue_duration(trace, "g", 0, 0.25, 0.8, 900, S2, ())
    u = dl.demand_parameter(trace, "g", 0, 0.25, 0.8, 900, t)
    d3 = dl.initial_queue_delay(trace, "g", 0, u, t, 900, 0.25, S2, ())
    assert (t, u, d3) == (0.0, 0.0, 0.0)


def test_eq_6_13_t_less_than_T(trace):
    # Qb = 10, c = 900, X = 0.8: t = min(0.25, 10/(900 x 0.2)) = 1/18 h; u = 0 (t < T)
    # d3 = 1800 x 10 x (1 + 0) x (1/18)/(900 x 0.25) = 1000/225 = 4.444...
    t = dl.queue_duration(trace, "g", 10, 0.25, 0.8, 900, S2, ())
    u = dl.demand_parameter(trace, "g", 10, 0.25, 0.8, 900, t)
    d3 = dl.initial_queue_delay(trace, "g", 10, u, t, 900, 0.25, S2, ())
    assert t == pytest.approx(1 / 18)
    assert u == 0.0
    assert d3 == pytest.approx(1000 / 225)


def test_eq_6_14_computed_as_printed_when_non_negative(trace):
    # c = 100, T = 0.25, X = 0.5, Qb = 60: t = min(0.25, 60/(100 x 0.5)) = 0.25 = T
    # u = 1 - 100 x 0.25/(60 x 0.5) = 1 - 25/30 = 1/6
    # d3 = 1800 x 60 x (7/6) x 0.25/(100 x 0.25) = 1260
    t = dl.queue_duration(trace, "g", 60, 0.25, 0.5, 100, S2, ())
    u = dl.demand_parameter(trace, "g", 60, 0.25, 0.5, 100, t)
    d3 = dl.initial_queue_delay(trace, "g", 60, u, t, 100, 0.25, S2, ())
    assert t == 0.25
    assert u == pytest.approx(1 / 6)
    assert d3 == pytest.approx(1260)


@pytest.mark.erratum
def test_e6_18_negative_u_raises(trace):
    # Qb = 100, c = 900, X = 0.8: t = T; u = 1 - 225/(100 x 0.2) = -10.25 < 0
    t = dl.queue_duration(trace, "g", 100, 0.25, 0.8, 900, S2, ())
    assert t == 0.25
    with pytest.raises(CalculationError) as exc:
        dl.demand_parameter(trace, "g", 100, 0.25, 0.8, 900, t)
    assert exc.value.issue.code == "eq_6_14_negative"
    assert "E6-18" in exc.value.issue.errata


@pytest.mark.erratum
def test_e6_18_division_by_zero_raises(trace):
    # X >= 1 and Qb > 0: t = T (limit of min), u has Qb x 0 in its denominator
    t = dl.queue_duration(trace, "g", 10, 0.25, 1.0, 900, S2, ())
    assert t == 0.25
    with pytest.raises(CalculationError) as exc:
        dl.demand_parameter(trace, "g", 10, 0.25, 1.2, 900, t)
    assert exc.value.issue.code == "eq_6_14_undefined"


@pytest.mark.erratum
def test_e6_18_stops_the_whole_analysis():
    from indo_hcm.engine.facilities.signalized import analyze
    inp = intersection(approaches=(approach(groups=(group(initial_queue=500.0),), volumes={"T": 1000.0}),))
    with pytest.raises(CalculationError):
        analyze(inp)


# --------------------------------------------------------------------------- Eq 6.15, 6.16, 6.8
def test_eq_6_15_approach_delay(trace):
    # (30 x 600 + 60 x 200)/(600 + 200) = 30000/800 = 37.5
    assert dl.weighted_delay(trace, "B20", "Eq 6.15", "a", "dA", [("A", 30, 600), ("B", 60, 200)], (), ()) \
        == pytest.approx(37.5)


def test_eq_6_16_intersection_delay(trace):
    # (40 x 1000 + 20 x 1000 + 70 x 500)/2500 = 95000/2500 = 38
    parts = [("N", 40, 1000), ("E", 20, 1000), ("S", 70, 500)]
    assert dl.weighted_delay(trace, "B21", "Eq 6.16", "i", "dI", parts, (), ()) == pytest.approx(38)


def test_eq_6_8_critical_vc_from_analysis():
    from indo_hcm.engine.facilities.signalized import analyze

    from .conftest import two_approach
    # NB: v = 720, SF = 5040 -> 1/7; EB: v = 2000, SF = 5040 -> 0.396825...
    # XI = (720/5040 + 2000/5040) x 120/(120 - 12) = (2720/5040) x (120/108) = 0.599647...
    r = analyze(two_approach(lost_time=12.0))
    assert r.intersection.critical_vc == pytest.approx((2720 / 5040) * 120 / 108)


# --------------------------------------------------------------------------- Step F: 0.9 d1 term stored
def test_adjusted_uniform_delay_term_is_reported(trace):
    k = registry.get("R6-13a")
    assert dl.adjusted_uniform_delay(42.1875) == k.value * 42.1875
    dl.control_delay(trace, "g", 42.1875, 7.5, 1.0)
    assert "= 37.96875 + 7.5 + 1 =" in trace.steps[-1].substituted  # the 0.9 d1 term is shown


def test_group_result_d1_adjusted_adds_up():
    from indo_hcm.engine.facilities.signalized import analyze

    from .manual_examples import EXAMPLE_POLICY, example_2
    for g in analyze(example_2(), EXAMPLE_POLICY).groups:
        assert g.d1_adjusted == registry.get("R6-13a").value * g.d1
        assert g.d1_adjusted + g.d2 + g.d3 == g.delay
