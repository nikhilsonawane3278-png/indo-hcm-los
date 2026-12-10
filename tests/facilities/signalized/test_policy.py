"""Each setting S1-S12 changes only the values it should, and is recorded in the StepTrace."""

from __future__ import annotations

import dataclasses as dc

import pytest

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.facilities.signalized.inputs import Phase, prefill_effective_green
from indo_hcm.engine.policy import APPROVED_DEFAULT, OPTIONS, SETTING_IDS, Chapter6Policy

from .conftest import approach, group, intersection, replace_approach, replace_group, two_approach

FIELDS = ("v", "usf0", "fbb", "fbr", "fis", "sf", "g", "capacity", "x", "d1", "d2", "d3", "delay")


def changed(r1, r2):
    out = set()
    for a, b in zip(r1.groups, r2.groups):
        for f in FIELDS:
            if getattr(a, f) != pytest.approx(getattr(b, f), rel=1e-12, abs=1e-12):
                out.add(f)
    return out


def steps_with(result, setting_id):
    return [s for s in result.trace.steps if any(sid == setting_id for sid, _ in s.settings)]


def test_approved_defaults():
    p = APPROVED_DEFAULT
    assert (p.volume_basis, p.delay_capacity, p.effective_green, p.lost_time, p.critical_group, p.los_boundary,
            p.surge_method, p.surge_green, p.surge_edge, p.fbr_width, p.rt_exclusive_width, p.bus_blockage_time,
            p.cycle_check) == ("eq_6_1", "movement_group", "user_input", "user_input", "max_flow_ratio", "worse",
                               "table_6_5", "displayed_G", "upper_band", "ge_7", "user_input", "default_18s", "warn")


def test_every_setting_has_an_id_and_options():
    assert set(OPTIONS) == set(SETTING_IDS)
    assert sorted({int(s[1:]) for s in SETTING_IDS.values()}) == list(range(1, 13))


def test_invalid_option_rejected():
    with pytest.raises(ValueError):
        Chapter6Policy(volume_basis="hcm")


def test_changed_from_default_reports_only_changes():
    assert Chapter6Policy(los_boundary="better").changed_from_default() == {"los_boundary": "better"}


# S1 ------------------------------------------------------------------------
def test_s1_volume_basis_changes_volume_x_and_delay_only():
    inp = two_approach()
    r1, r2 = analyze(inp), analyze(inp, Chapter6Policy(volume_basis="example_convention"))
    assert changed(r1, r2) == {"v", "x", "d1", "d2", "delay"}
    assert r1.groups[0].v == pytest.approx(648 / 0.9) and r2.groups[0].v == pytest.approx(648 * 0.9)
    b4 = [s for s in r2.trace.steps if s.step_id == "B4"]
    assert all(("S1", "volume_basis=example_convention") in s.settings and "E6-01" in s.errata for s in b4)
    assert all("E6-01" not in s.errata for s in r1.trace.steps if s.step_id == "B4")
    # delay weights follow the same basis (Eq. 6.15/6.16)
    assert r2.approaches[0].volume == pytest.approx(648 * 0.9)


# S2 ------------------------------------------------------------------------
def test_s2_delay_capacity_changes_d2_only():
    inp = two_approach()
    r1, r2 = analyze(inp), analyze(inp, Chapter6Policy(delay_capacity="intersection"))
    assert changed(r1, r2) == {"d2", "delay"}
    d2 = [s for s in r2.trace.steps if s.step_id == "B16"]
    c_int = sum(g.capacity for g in r2.groups)
    assert all(next(i.value for i in s.inputs if i.name == "cSI") == pytest.approx(c_int) for s in d2)
    assert all("E6-02" in s.errata and ("S2", "delay_capacity=intersection") in s.settings for s in d2)


def test_s2_eq_6_14_keeps_lowercase_c():
    # With Qb > 0 and t = T, u uses the movement-group c even under the intersection option (confirmed).
    from indo_hcm.engine.facilities.signalized import delay as dl
    from indo_hcm.engine.trace import StepTrace
    tr = StepTrace()
    u = dl.demand_parameter(tr, "g", 60, 0.25, 0.5, 100, 0.25)
    assert next(i.value for i in tr.steps[-1].inputs if i.name == "c") == 100
    assert u == pytest.approx(1 / 6)


# S3 ------------------------------------------------------------------------
def test_s3_effective_green():
    inp = replace_group(intersection(), effective_green=28.0)                    # user g differs from G - amber = 30
    r1 = analyze(inp)
    r2 = analyze(inp, Chapter6Policy(effective_green="G_minus_amber"))
    assert r1.groups[0].g == 28.0 and r2.groups[0].g == 30.0
    assert changed(r1, r2) == {"g", "capacity", "x", "d1", "d2", "delay"}
    assert prefill_effective_green(Phase("P", 33, 3)) == 30
    assert steps_with(r2, "S3")[0].substituted.startswith("G - amber")


def test_s3_same_when_user_enters_prefill():
    inp = intersection()   # g = 30 = 33 - 3
    assert changed(analyze(inp), analyze(inp, Chapter6Policy(effective_green="G_minus_amber"))) == set()


# S4 ------------------------------------------------------------------------
def test_s4_lost_time():
    inp = two_approach(lost_time=12.0)
    r1 = analyze(inp)
    r2 = analyze(inp, Chapter6Policy(lost_time="cycle_minus_effective_greens"))
    assert changed(r1, r2) == set()
    assert r1.intersection.lost_time == 12.0 and r1.intersection.lost_time_method == "user input"
    assert r2.intersection.lost_time == pytest.approx(120 - (30 + 78))   # C - sum of critical g = 12
    assert "C minus" in r2.intersection.lost_time_method
    r3 = analyze(two_approach())
    assert r3.intersection.critical_vc is None and "not given" in r3.intersection.critical_vc_note


# S5 ------------------------------------------------------------------------
def test_s5_critical_group_is_highest_flow_ratio():
    # Two groups in P1: A (L+T) v/SF higher than B (R)
    a = approach(groups=(group(id="A", movements=("L", "T"), width=4.0), group(id="B", movements=("R",), width=3.0)),
                 volumes={"L": 100.0, "T": 500.0, "R": 50.0})
    r = analyze(intersection(approaches=(a,)))
    ratios = {g.group_id: g.flow_ratio for g in r.groups}
    assert ratios["A"] > ratios["B"]
    assert r.intersection.critical_groups == ("A",)
    b13 = [s for s in r.trace.steps if s.step_id == "B13"][0]
    assert ("S5", "critical_group=max_flow_ratio") in b13.settings


# S6 ------------------------------------------------------------------------
def test_s6_changes_only_los():
    inp = two_approach()
    r1, r2 = analyze(inp), analyze(inp, Chapter6Policy(los_boundary="better"))
    assert changed(r1, r2) == set()
    assert steps_with(r2, "S6")


# S7 ------------------------------------------------------------------------
def test_s7_surge_method_changes_fis_and_downstream():
    inp = replace_approach(replace_group(intersection(), surge_duration=2.0), anticipation_effect=True)
    r1 = analyze(inp)
    r2 = analyze(inp, Chapter6Policy(surge_method="annexure_6g"))
    assert r1.groups[0].fis == 1.044            # G = 33 -> '30 - 45' row
    assert r2.groups[0].fis == pytest.approx(32 / 30)   # (30 + 2)/30
    assert changed(r1, r2) == {"fis", "sf", "capacity", "x", "d1", "d2", "delay"}


# S8 ------------------------------------------------------------------------
def test_s8_which_green_selects_the_row():
    # Displayed G = 33 s -> '30 - 45' (1.044); effective g = 28 s -> '15 - 30' (1.067)
    inp = replace_approach(replace_group(intersection(), effective_green=28.0), anticipation_effect=True)
    r1 = analyze(inp)
    r2 = analyze(inp, Chapter6Policy(surge_green="effective_g"))
    assert r1.groups[0].fis == 1.044 and r2.groups[0].fis == 1.067
    assert changed(r1, r2) == {"fis", "sf", "capacity", "x", "d1", "d2", "delay"}
    b9 = [s for s in r2.trace.steps if s.step_id == "B9"][0]
    assert ("S8", "surge_green=effective_g") in b9.settings


@pytest.mark.parametrize("edge,expected", [("upper_band", 1.044), ("lower_band", 1.067)])
def test_s8_edge_rule(edge, expected):
    phases = (Phase("P1", 30.0, 3.0), Phase("P2", 84.0, 3.0))      # G exactly 30 s
    inp = replace_approach(replace_group(intersection(phases=phases), effective_green=27.0), anticipation_effect=True)
    r = analyze(inp, Chapter6Policy(surge_edge=edge))
    assert r.groups[0].fis == expected
    b9 = [s for s in r.trace.steps if s.step_id == "B9"][0]
    assert ("S8", f"surge_edge={edge}") in b9.settings and any("shared band edge" in n for n in b9.notes)


# S9 ------------------------------------------------------------------------
@pytest.mark.parametrize("rule,expected", [("ge_7", 4.5 / 7), ("gt_7", 1.0)])
def test_s9_fbr_width_at_exactly_7_m(rule, expected):
    inp = replace_approach(intersection(), exclusive_right_phase=True, volumes_pcu={"T": 600.0, "R": 48.0})
    inp = replace_approach(inp, groups=(group(movements=("L", "T")), group(id="NB-R", movements=("R",),
                                                                            width=3.0, phases=("P2",), g=10.0)))
    r = analyze(inp, Chapter6Policy(fbr_width=rule))
    assert r.groups[0].fbr == pytest.approx(expected)
    b8 = [s for s in r.trace.steps if s.step_id == "B8"][0]
    assert ("S9", f"fbr_width={rule}") in b8.settings and "E6-10" in b8.errata


# S10 -----------------------------------------------------------------------
def test_s10_exclusive_right_turn_width_is_the_user_value():
    # A 2.5 m right-turn group: USF0 = 630 (w < 7), SF = 2.5 x 630 = 1575 (Example 2 value); 3 m is never used
    inp = replace_approach(intersection(), exclusive_right_phase=True, volumes_pcu={"T": 600.0, "R": 48.0})
    inp = replace_approach(inp, groups=(group(movements=("L", "T"), width=7.0),
                                        group(id="NB-R", movements=("R",), width=2.5, phases=("P2",), g=10.0)))
    r = analyze(inp)
    rt = r.groups[1]
    assert rt.w == 2.5 and rt.sf == pytest.approx(1575)
    assert Chapter6Policy().rt_exclusive_width == "user_input"


# S11 -----------------------------------------------------------------------
@pytest.mark.parametrize("opt,extra,tb", [
    ("default_18s", {}, 18.0),
    ("land_use_table_6G1", {"land_use": "TRANSIT"}, 29.08),
    ("user_value", {"bus_blockage_time": 15.0}, 15.0),
])
def test_s11_bus_blockage_time(opt, extra, tb):
    inp = replace_approach(intersection(), bus_stop_within_75m=True, buses_per_hour=100.0, **extra)
    r = analyze(inp, Chapter6Policy(bus_blockage_time=opt))
    assert r.groups[0].fbb == pytest.approx((7 - 3 * tb * 100 / 3600) / 7)
    b7 = [s for s in r.trace.steps if s.step_id == "B7"][0]
    assert next(i.value for i in b7.inputs if i.name == "tb") == tb
    assert ("S11", f"bus_blockage_time={opt}") in b7.settings


# S12 -----------------------------------------------------------------------
def test_s12_cycle_check_warns_and_uses_entered_c():
    inp = dc.replace(intersection(), cycle_length=110.0)     # phases sum to 120
    r = analyze(inp)
    w = [i for i in r.warnings if i.code == "cycle_sum"]
    assert w and "E6-05" in w[0].errata
    assert r.groups[0].g_over_c == pytest.approx(30 / 110)


def test_no_warning_when_cycle_matches():
    assert not [i for i in analyze(intersection()).warnings if i.code == "cycle_sum"]


def test_result_lists_interpretations_used():
    r = analyze(two_approach(lost_time=12.0))
    assert {"S1", "S2", "S3", "S4", "S5", "S6"} <= set(r.interpretations)
    assert all(" - " in v for v in r.interpretations.values())
