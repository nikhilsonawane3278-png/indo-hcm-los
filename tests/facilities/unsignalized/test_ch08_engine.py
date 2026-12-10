"""Chapter 8 engine (Step B): every step against an independent hand calculation.

The expected values here are computed in the test from manual values typed again
from the page images (Tables 8.3, 8.6, 8.7, 8.8; Eq 8.1-8.14), not read from
the engine's registry, so an error in either shows up.
"""

from __future__ import annotations

import math

import pytest

from indo_hcm.engine.facilities.unsignalized import analyze
from indo_hcm.engine.facilities.unsignalized import calculate as calc
from indo_hcm.engine.facilities.unsignalized.policy import Chapter8Policy
from indo_hcm.engine.trace import StepTrace
from indo_hcm.engine.validation import CalculationError

from .conftest import VOLS, make

PCU = {"TW_T": 0.48, "TW": 0.34, "AUTO": 0.98, "SC": 1.00, "BC": 1.29, "LCV": 1.70, "BUS": 2.29, "TAT": 2.38,
       "MAT": 3.06, "TRAC": 1.62, "TRAC_TRAILER": 3.13, "CY": 0.42, "CY_RICK": 1.29, "ADV": 3.85}
LARGE = {"LCV", "BUS", "TAT", "MAT", "TRAC", "TRAC_TRAILER", "ADV"}
# four-lane divided, standard car: (tc,base, fLV, a, b)
FOUR_SC = {"RTMA": (2.7, 0.46, 0.80, 1.30), "RTMI": (3.8, 0.88, 1.00, 2.16), "THMI": (6.8, 0.58, 0.90, 5.04)}
TWO_SC = {"RTMA": (3.5, 0.78, 0.70, -0.11), "RTMI": (3.8, 0.01, 0.80, 0.72), "THMI": (4.9, 0.07, 1.10, 0.72)}
ROW = {1: "RTMA", 4: "RTMA", 7: "RTMI", 10: "RTMI", 8: "THMI", 11: "THMI"}
FOUR_EQ = {1: {5: 1}, 4: {2: 1}, 7: {4: 1, 5: 1, 1: 1, 2: .5}, 10: {1: 1, 2: 1, 4: 1, 5: .5},
           8: {4: 1, 5: 1, 1: 1, 2: 1, 10: 1}, 11: {1: 1, 2: 1, 4: 1, 5: 1, 7: 1}}
TWO_EQ = {1: {5: 1.5, 6: 1, 7: 1}, 4: {2: 1.5, 3: 1, 10: 1}, 7: {4: 1, 5: 1, 1: 1, 2: 1}, 10: {1: 1, 2: 1, 4: 1, 5: 1},
          8: {4: 1, 5: 1, 1: 1, 2: 1, 3: 1, 10: 1}, 11: {1: 1, 2: 1, 4: 1, 5: 1, 6: 1, 7: 1}}


def hand_flow(m, vols=VOLS):
    return sum(n * (PCU["TW_T"] if cls == "TW" and m in (2, 5) else PCU[cls]) for cls, n in vols.get(m, {}).items())


def hand_plv(streams, vols=VOLS):
    """Weighted by the Vc-equation coefficients (S8-9 default); a list means weight 1 each."""
    weights = streams if isinstance(streams, dict) else {s: 1 for s in streams}
    large = sum(w * n for s, w in weights.items() for cls, n in vols.get(s, {}).items() if cls in LARGE)
    total = sum(w * n for s, w in weights.items() for n in vols.get(s, {}).values())
    return 100 * large / total


def hand_movement(m, eqs, params, vols=VOLS):
    vc = sum(c * hand_flow(s, vols) for s, c in eqs[m].items())
    plv = hand_plv(eqs[m], vols)
    base, flv, a, b = params[ROW[m]]
    tc = base + flv * math.log(plv)
    tf = 0.6 * tc
    cap = a * vc * math.exp(-vc * (tc - b) / 3600) / (1 - math.exp(-vc * tf / 3600))
    return vc, plv, tc, tf, cap, hand_flow(m, vols) / cap


def hand_los(x):
    for label, hi in (("A", 0.15), ("B", 0.35), ("C", 0.55), ("D", 0.80), ("E", 1.00)):
        if x <= hi and not (label == "A" and x == 0.15):
            return label
    return "F"


# --------------------------------------------------------------------------- flows (C2, C3)
@pytest.mark.parametrize("m", range(1, 13))
def test_movement_flows_use_table_8_3_and_tw_rule(m):
    r = analyze(make())
    assert r.flows[m] == pytest.approx(hand_flow(m), rel=1e-12)


def test_tw_pcu_depends_on_movement():
    mv = calc.movements()
    assert calc.pcu_factor(mv[2], "TW", {})[:2] == (0.48, "TW_MAJOR_THROUGH")
    assert calc.pcu_factor(mv[5], "TW", {})[:2] == (0.48, "TW_MAJOR_THROUGH")
    for n in (1, 3, 4, 6, 7, 8, 9, 10, 11, 12):
        assert calc.pcu_factor(mv[n], "TW", {})[:2] == (0.34, "TW_OTHER")
    assert calc.pcu_factor(mv[1], "TRAC_TRAILER", {})[:2] == (3.13, "TRAC_TRAILER")
    assert calc.pcu_factor(mv[1], "TRAC", {})[:2] == (1.62, "TRAC")


# --------------------------------------------------------------------------- full chain, both configurations
@pytest.mark.parametrize("config,eqs,params", [("FOUR_LANE_DIVIDED", FOUR_EQ, FOUR_SC),
                                               ("TWO_LANE_UNDIVIDED", TWO_EQ, TWO_SC)])
@pytest.mark.parametrize("m", [1, 4, 7, 10, 8, 11])
def test_every_stage_matches_hand_calculation(config, eqs, params, m):
    r = analyze(make(major_configuration=config))
    got = r.movement(m)
    vc, plv, tc, tf, cap, x = hand_movement(m, eqs, params)
    assert got.status == "computed"
    assert got.vc == pytest.approx(vc, rel=1e-12)
    assert got.plv == pytest.approx(plv, rel=1e-12)
    assert got.tc == pytest.approx(tc, rel=1e-12)
    assert got.tf == pytest.approx(tf, rel=1e-12)
    assert got.capacity == pytest.approx(cap, rel=1e-12)
    assert got.vc_ratio == pytest.approx(x, rel=1e-12)
    assert got.los == hand_los(x)
    assert (got.tc_base, got.flv, got.a, got.b) == params[ROW[m]]


def test_only_ranked_movements_are_analysed():
    r = analyze(make())
    assert [m.movement for m in r.movements] == [1, 4, 7, 8, 10, 11]
    assert {m.movement: m.rank for m in r.movements} == {1: "2", 4: "2", 7: "3", 10: "3", 8: "4", 11: "4"}


def test_three_leg_analyses_movements_1_and_7_only():
    from .conftest import THREE_LEG_VOLS
    r = analyze(make(legs=3, volumes=THREE_LEG_VOLS))
    assert [m.movement for m in r.movements] == [1, 7]
    vc7 = hand_flow(5, THREE_LEG_VOLS) + hand_flow(1, THREE_LEG_VOLS) + 0.5 * hand_flow(2, THREE_LEG_VOLS)
    assert r.movement(7).vc == pytest.approx(vc7)  # v4 = 0 at a three-legged intersection
    assert not [i for i in r.issues if i.code == "volume_not_given"]


# --------------------------------------------------------------------------- S8-8 three-case dispatch
def _vc(r, m):
    return r.movement(m).vc, r.movement(m).vc_reference


def test_s8_8_four_lane_channelized_default_is_as_printed():
    r = analyze(make())
    for m in (1, 4, 7, 10, 8, 11):
        vc, ref = _vc(r, m)
        assert ref == {1: "Eq 8.1", 4: "Eq 8.2", 7: "Eq 8.5", 10: "Eq 8.6", 8: "Eq 8.9", 11: "Eq 8.10"}[m]
        assert vc == pytest.approx(sum(c * hand_flow(s) for s, c in FOUR_EQ[m].items()))


def test_s8_8_four_lane_not_channelized_both():
    r = analyze(make(lt3_channelized=False, lt6_channelized=False))
    f = hand_flow
    assert _vc(r, 1) == (pytest.approx(f(5) + f(6)), "Eq 8.1 + v6 (Sec. 8.5.3, p. 8-9)")
    assert _vc(r, 4) == (pytest.approx(f(2) + f(3)), "Eq 8.2 + v3 (Sec. 8.5.3, p. 8-9)")
    assert _vc(r, 8) == (pytest.approx(sum(f(s) for s in (4, 5, 1, 2, 3, 10))), "Eq 8.11 (Sec. 8.5.3, p. 8-11)")
    assert _vc(r, 11) == (pytest.approx(sum(f(s) for s in (1, 2, 4, 5, 6, 7))), "Eq 8.12 (Sec. 8.5.3, p. 8-11)")
    assert _vc(r, 7)[1] == "Eq 8.5" and _vc(r, 10)[1] == "Eq 8.6"  # rank 3 unchanged


def test_s8_8_one_left_turn_open_changes_only_its_movements():
    r = analyze(make(lt6_channelized=False))
    assert _vc(r, 1)[1].startswith("Eq 8.1 + v6") and _vc(r, 11)[1].startswith("Eq 8.12")
    assert _vc(r, 4)[1] == "Eq 8.2" and _vc(r, 8)[1] == "Eq 8.9"
    r = analyze(make(lt3_channelized=False))
    assert _vc(r, 4)[1].startswith("Eq 8.2 + v3") and _vc(r, 8)[1].startswith("Eq 8.11")
    assert _vc(r, 1)[1] == "Eq 8.1" and _vc(r, 11)[1] == "Eq 8.10"


def test_s8_8_as_printed_option_ignores_channelization_with_warning():
    r = analyze(make(lt3_channelized=False, lt6_channelized=False), Chapter8Policy(left_turn_rule="as_printed"))
    assert [_vc(r, m)[1] for m in (1, 4, 8, 11)] == ["Eq 8.1", "Eq 8.2", "Eq 8.9", "Eq 8.10"]
    assert [i.code for i in r.issues].count("lt_as_printed") == 2


def test_s8_8_two_lane_always_printed_and_flag_warns():
    r = analyze(make(major_configuration="TWO_LANE_UNDIVIDED", lt3_channelized=True))
    assert [_vc(r, m)[1] for m in (1, 4, 7, 10, 8, 11)] == ["Eq 8.3", "Eq 8.4", "Eq 8.7", "Eq 8.8", "Eq 8.11",
                                                           "Eq 8.12"]
    assert any(i.code == "lt_two_lane" and "E8-26" in i.errata for i in r.issues)


def test_unchannelized_branch_cites_pages_and_erratum_in_trace():
    r = analyze(make(lt3_channelized=False, lt6_channelized=False))
    steps = {s.scope: s for s in r.trace.steps if s.step_id == "C4"}
    assert "R8-27a" in steps["movement 1"].refdata_ids and "p. 8-9" in steps["movement 1"].reference
    assert "R8-27c" in steps["movement 8"].refdata_ids and "p. 8-11" in steps["movement 8"].reference
    assert all("E8-26" in steps[f"movement {m}"].errata for m in (1, 4, 8, 11))
    assert "E8-26" not in steps["movement 7"].errata


# --------------------------------------------------------------------------- PLV settings
def test_plv_proportion_option():
    t = StepTrace()
    inp = make()
    p = calc.large_vehicle_share(t, inp, Chapter8Policy(plv_units="proportion"), 1, [(5, 1)])
    assert p == pytest.approx(hand_plv([5]) / 100)


def test_plv_pcu_basis_and_weights():
    t = StepTrace()
    inp = make()
    terms = [(4, 1.0), (5, 1.0), (1, 1.0), (2, 0.5)]
    w = calc.large_vehicle_share(t, inp, Chapter8Policy(plv_weights="weighted"), 7, terms)
    num = sum(c * n for s, c in terms for cls, n in VOLS[s].items() if cls in LARGE)
    den = sum(c * n for s, c in terms for n in VOLS[s].values())
    assert w == pytest.approx(100 * num / den)
    u = calc.large_vehicle_share(t, inp, Chapter8Policy(plv_weights="unweighted"), 7, terms)
    assert u == pytest.approx(hand_plv([4, 5, 1, 2])) and u != pytest.approx(w)
    p = calc.large_vehicle_share(t, inp, Chapter8Policy(plv_basis="pcu"), 1, [(5, 1.0)])
    num = sum(n * (PCU[c]) for c, n in VOLS[5].items() if c in LARGE)
    den = sum(n * (PCU["TW_T"] if c == "TW" else PCU[c]) for c, n in VOLS[5].items())
    assert p == pytest.approx(100 * num / den)


def test_plv_user_selected_classes():
    t = StepTrace()
    pol = Chapter8Policy(large_vehicle_set="user_selected", large_vehicle_classes=("TAT",))
    p = calc.large_vehicle_share(t, make(), pol, 1, [(5, 1.0)])
    assert p == pytest.approx(100 * 110 / (225 + 511 + 73 + 110))


def test_default_large_set_excludes_cycles_and_rickshaws():
    assert set(Chapter8Policy().large_classes()) == LARGE


# --------------------------------------------------------------------------- critical gap and capacity functions
def test_eq_8_13_and_zero_plv():
    t = StepTrace()
    assert calc.critical_gap(t, "s", 2.7, 0.457, 16.94, Chapter8Policy()) == pytest.approx(2.7 + 0.457 * math.log(16.94))
    with pytest.raises(CalculationError) as e:
        calc.critical_gap(t, "s", 2.7, 0.46, 0.0, Chapter8Policy())
    assert e.value.issue.code == "plv_zero"


def test_eq_8_14_reproduces_printed_capacity_from_printed_inputs():
    """Function-level check with the printed Example 2 movement 1 inputs (Table 8.19): 707."""
    t = StepTrace()
    c = calc.capacity(t, "s", 1215, 3.99, 0.6 * 3.99, 0.8, 1.3)
    assert round(c) == 707


def test_eq_8_14_zero_conflicting_flow_is_an_error():
    with pytest.raises(CalculationError) as e:
        calc.capacity(StepTrace(), "s", 0.0, 3.0, 1.8, 0.8, 1.3)
    assert e.value.issue.code == "vc_zero"


def test_follow_up_is_sixty_percent():
    assert calc.follow_up_time(StepTrace(), "s", 5.0) == pytest.approx(3.0)


def test_blank_cell_raises_in_function():
    with pytest.raises(CalculationError) as e:
        calc.gap_parameters(StepTrace(), "TWO_LANE_UNDIVIDED", "RT_FROM_MINOR", "s", Chapter8Policy(gap_column="BC"))
    assert e.value.issue.code == "blank_cell" and "E8-22" in e.value.issue.errata


def test_non_default_column_used_where_printed():
    r = analyze(make(), Chapter8Policy(gap_column="BUS"))
    assert (r.movement(1).tc_base, r.movement(1).flv) == (3.6, 0.53)
    assert (r.movement(8).tc_base, r.movement(8).flv) == (7.9, 0.44)


# --------------------------------------------------------------------------- LOS (Table 8.9, S8-12)
@pytest.mark.parametrize("x,worse,better", [
    (0.0, "A", "A"), (0.1499, "A", "A"), (0.15, "B", "B"), (0.155, "B", "B"), (0.16, "B", "B"),
    (0.35, "B", "B"), (0.355, "C", "B"), (0.55, "C", "C"), (0.555, "D", "C"), (0.80, "D", "D"),
    (0.805, "E", "D"), (1.0, "E", "E"), (1.0001, "F", "F"), (3.0, "F", "F"),
])
def test_los_bands_and_gaps(x, worse, better):
    assert calc.level_of_service(StepTrace(), "s", x, Chapter8Policy()) == worse
    assert calc.level_of_service(StepTrace(), "s", x, Chapter8Policy(los_boundary="better")) == better


def test_los_gap_is_disclosed_in_trace():
    t = StepTrace()
    calc.level_of_service(t, "s", 0.355, Chapter8Policy())
    assert "E8-17" in t.steps[-1].errata and t.steps[-1].notes


# --------------------------------------------------------------------------- site-specific overrides
def test_site_specific_critical_gap_replaces_eq_8_13():
    r = analyze(make(site_critical_gap={1: 3.4}))
    m = r.movement(1)
    assert m.tc == 3.4 and m.tc_source == "site-specific (Annexure 8A)" and m.plv is None
    step = next(s for s in r.trace.steps if s.scope == "movement 1" and s.step_id == "C7")
    assert "E8-24" in step.errata and "R8-24" in step.refdata_ids
    assert any(i.code == "site_specific" for i in r.issues)


def test_site_specific_pcu_replaces_table_8_3():
    r = analyze(make(site_pcu={"LCV": 2.0}))
    expected = sum(n * (2.0 if c == "LCV" else (PCU["TW"] if c == "TW" else PCU[c])) for c, n in VOLS[1].items())
    assert r.flows[1] == pytest.approx(expected)
    step = next(s for s in r.trace.steps if s.scope == "movement 1" and s.step_id == "C2")
    assert any("Annexure 8B" in i.origin for i in step.inputs)


def test_site_tc_allows_two_lane_column_with_blanks():
    """A blank column is acceptable only where every affected movement has a site-specific gap."""
    r = analyze(make(major_configuration="TWO_LANE_UNDIVIDED", site_critical_gap={7: 4.0, 10: 4.0, 8: 5.0, 11: 5.0}),
                Chapter8Policy(gap_column="BC"))
    assert r.movement(7).tc == 4.0 and r.movement(1).tc_base == 3.9


# --------------------------------------------------------------------------- zero demand / skip
def test_zero_demand_movement_with_zero_conflict_is_skipped_with_warning():
    vols = dict(VOLS)
    vols[2] = {}
    vols[4] = {}
    r = analyze(make(volumes=vols))
    m4 = r.movement(4)
    assert m4.status == "not computed" and m4.capacity is None and m4.los is None
    assert any(i.code == "not_computed" and i.scope == "movement 4" for i in r.issues)


def test_demand_with_zero_conflicting_flow_stops_the_analysis():
    vols = dict(VOLS)
    vols[2] = {}
    with pytest.raises(CalculationError):
        analyze(make(volumes=vols))  # movement 4 has demand, Vc4 = v2 = 0


def test_zero_demand_movement_with_conflict_is_computed_as_los_a():
    vols = dict(VOLS)
    vols[1] = {}
    r = analyze(make(volumes=vols))
    assert r.movement(1).status == "computed" and r.movement(1).vc_ratio == 0 and r.movement(1).los == "A"
