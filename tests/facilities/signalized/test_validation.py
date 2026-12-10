"""Every input error (E) and warning (W) rule triggers, with the right scope and source."""

from __future__ import annotations

import dataclasses as dc

import pytest

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.facilities.signalized.inputs import Phase, validate
from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.engine.validation import InputError, Issue

from .conftest import approach, group, intersection, replace_approach, replace_group

BASE = intersection()


def codes(inp, policy=None, severity=None):
    return {i.code for i in validate(inp, policy or Chapter6Policy()) if severity is None or i.severity == severity}


def test_complete_case_is_clean():
    from .conftest import two_approach
    issues = validate(two_approach(lost_time=12.0), Chapter6Policy())
    assert issues == []


def _two_groups(**g2):
    return replace_approach(BASE, groups=(group(id="A", movements=("L", "T"), width=4.0),
                                          group(id="B", movements=("R",), width=3.0, **g2)))


ERROR_CASES = {
    "name": dc.replace(BASE, name=""),
    "cycle": dc.replace(BASE, cycle_length=0.0),
    "T": dc.replace(BASE, analysis_period=0.0),
    "L": dc.replace(BASE, lost_time=130.0),
    "phases": dc.replace(BASE, phases=()),
    "phase_ids": dc.replace(BASE, phases=(Phase("P1", 33, 3), Phase("P1", 81, 3))),
    "G": dc.replace(BASE, phases=(Phase("P1", 0, 3), Phase("P2", 81, 3))),
    "Y": dc.replace(BASE, phases=(Phase("P1", 33, -1), Phase("P2", 81, 3))),
    "approaches": dc.replace(BASE, approaches=()),
    "approach_ids": dc.replace(BASE, approaches=(approach(), approach())),
    "w": replace_approach(BASE, width=0.0),
    "phf": replace_approach(BASE, phf=1.2),
    "lanes": replace_approach(BASE, lanes=0),
    "volumes": replace_approach(BASE, volumes_classified={"T": {"CAR": 10}}),     # both given
    "movement": replace_approach(BASE, volumes_pcu={"U": 10.0}),
    "vol": replace_approach(BASE, volumes_pcu={"T": -1.0}),
    "class": replace_approach(BASE, volumes_pcu=None, volumes_classified={"T": {"TRACTOR": 10}}),
    "nB": replace_approach(BASE, buses_per_hour=-1.0),
    "groups": replace_approach(BASE, groups=()),
    "group_ids": replace_approach(BASE, groups=(group(id="X", movements=("L", "T"), width=4.0),
                                                group(id="X", movements=("R",), width=3.0))),
    "group_moves": replace_group(BASE, movements=("U",)),
    "gw": replace_group(BASE, width=0.0),
    "group_phase": replace_group(BASE, phases=("P9",)),
    "g": replace_group(BASE, effective_green=None),
    "g_range": replace_group(BASE, effective_green=130.0),
    "Qb": replace_group(BASE, initial_queue=-1.0),
    "wr": replace_group(BASE, wr=8.0),
    "dup_move": replace_approach(BASE, groups=(group(id="A", movements=("L", "T"), width=4.0),
                                               group(id="B", movements=("T", "R"), width=3.0))),
    "unassigned": replace_approach(replace_group(BASE, movements=("L", "T")), volumes_pcu={"T": 600.0, "R": 48.0}),
    "vol_zero": replace_approach(BASE, volumes_pcu={"T": 0.0}),  # Step F: Eq. 6.15 undefined (found by AppTest)
    "fbb_group": replace_approach(_two_groups(), bus_stop_within_75m=True, buses_per_hour=100.0),
}


@pytest.mark.parametrize("code", sorted(ERROR_CASES))
def test_error_rule_triggers(code):
    assert code in codes(ERROR_CASES[code], severity="E")


@pytest.mark.parametrize("code", sorted(ERROR_CASES))
def test_error_blocks_analysis(code):
    with pytest.raises(InputError) as exc:
        analyze(ERROR_CASES[code])
    assert any(i.code == code for i in exc.value.issues)


POLICY_ERROR_CASES = [
    ("land_use", Chapter6Policy(bus_blockage_time="land_use_table_6G1"),
     replace_approach(BASE, bus_stop_within_75m=True, buses_per_hour=50.0, land_use="FARM")),
    ("tb", Chapter6Policy(bus_blockage_time="user_value"),
     replace_approach(BASE, bus_stop_within_75m=True, buses_per_hour=50.0)),
    ("SR_level", Chapter6Policy(), replace_approach(BASE, flare_effect=True)),
    ("SR", Chapter6Policy(surge_method="annexure_6g"),
     replace_approach(replace_group(BASE, surge_duration=2.0), flare_effect=True, surge_ratio=0.9)),
    ("TR", Chapter6Policy(surge_method="annexure_6g"), replace_approach(BASE, anticipation_effect=True)),
    ("g_multi", Chapter6Policy(effective_green="G_minus_amber"), replace_group(BASE, phases=("P1", "P2"))),
    ("surge_phase", Chapter6Policy(), replace_approach(replace_group(BASE, phases=("P1", "P2")),
                                                       anticipation_effect=True)),
]


@pytest.mark.parametrize("code,pol,inp", POLICY_ERROR_CASES, ids=[c[0] for c in POLICY_ERROR_CASES])
def test_policy_dependent_error_rule_triggers(code, pol, inp):
    assert code in codes(inp, pol, severity="E")


def test_every_error_code_is_tested():
    import re
    from pathlib import Path
    src = Path(__file__).resolve().parents[3] / "src/indo_hcm/engine/facilities/signalized/inputs.py"
    in_code = set(re.findall(r'^\s+E\("([A-Za-z0-9_]+)"', src.read_text(), flags=re.M))
    tested = set(ERROR_CASES) | {c[0] for c in POLICY_ERROR_CASES}
    assert in_code == tested


WARNING_CASES = {
    "T": dc.replace(BASE, analysis_period=0.5),
    "L_blank": BASE,
    "cycle_sum": dc.replace(BASE, cycle_length=110.0),
    "w_range": replace_group(replace_approach(BASE, width=12.0), width=12.0),
    "nB_cap": replace_approach(BASE, bus_stop_within_75m=True, buses_per_hour=250.0),
    "gw_sum": replace_group(BASE, width=6.0),
    "pattern": replace_approach(BASE, exclusive_right_lane=True),
    "phase_unused": dc.replace(BASE, phases=BASE.phases + (Phase("P3", 10, 3),)),
    "pcu_validity": replace_approach(BASE, volumes_pcu=None,
                                     volumes_classified={"T": {"CAR": 80, "HCV": 16, "BUS": 4}}),
}


@pytest.mark.parametrize("code", sorted(WARNING_CASES))
def test_warning_rule_triggers_and_analysis_proceeds(code):
    inp = WARNING_CASES[code]
    assert code in codes(inp, severity="W")
    r = analyze(inp)
    assert any(w.code == code for w in r.warnings)


def test_tb_value_warning():
    inp = replace_approach(BASE, bus_stop_within_75m=True, buses_per_hour=50.0, bus_blockage_time=15.0)
    assert "tb_value" in codes(inp, Chapter6Policy(bus_blockage_time="user_value"), "W")
    inp2 = dc.replace(inp, approaches=(dc.replace(inp.approaches[0], bus_blockage_time=29.08),))
    assert "tb_value" not in codes(inp2, Chapter6Policy(bus_blockage_time="user_value"), "W")


def test_every_warning_code_is_tested():
    import re
    from pathlib import Path
    src = Path(__file__).resolve().parents[3] / "src/indo_hcm/engine/facilities/signalized/inputs.py"
    in_code = set(re.findall(r'^\s+W\("([A-Za-z0-9_]+)"', src.read_text(), flags=re.M))
    assert in_code == set(WARNING_CASES) | {"tb_value"}


# E6-17 ----------------------------------------------------------------------
@pytest.mark.erratum
@pytest.mark.parametrize("hcv,bus,warn", [
    (15, 5, False),   # exactly 15 % HCV: valid under the footnote ('not more than 15 %')
    (16, 5, True),    # 16 %
    (5, 15, False),   # exactly 15 % buses
    (5, 16, True),
])
def test_e6_17_fifteen_percent_limit_in_vehicles(hcv, bus, warn):
    cars = 100 - hcv - bus
    inp = replace_approach(BASE, volumes_pcu=None, volumes_classified={"T": {"CAR": cars, "HCV": hcv, "BUS": bus}})
    issues = [i for i in validate(inp, Chapter6Policy()) if i.code == "pcu_validity"]
    assert bool(issues) is warn
    if warn:
        msg = issues[0].message
        assert "not more than 15 %" in msg and "less than 15% each" in msg   # both wordings quoted
        assert "E6-17" in issues[0].errata


@pytest.mark.erratum
def test_e6_17_share_counted_in_vehicles_not_pcu():
    # 14 HCV in 100 vehicles = 14 % (valid). In PCU it would be 14 x 1.6 / (86 + 22.4) = 20.7 %.
    inp = replace_approach(BASE, volumes_pcu=None, volumes_classified={"T": {"CAR": 86, "HCV": 14}})
    assert "pcu_validity" not in codes(inp)


def test_issue_severity_must_be_e_or_w():
    with pytest.raises(ValueError):
        Issue("X", "c", "m")


@pytest.mark.parametrize("code,inp", [
    ("movement", replace_approach(BASE, volumes_pcu=None, volumes_classified={"U": {"CAR": 10}})),
    ("vol", replace_approach(BASE, volumes_pcu=None, volumes_classified={"T": {"CAR": -5}})),
    ("group_phase", replace_group(BASE, phases=())),
], ids=["classified-movement", "classified-negative", "no-phase"])
def test_other_paths_to_the_same_error(code, inp):
    assert code in codes(inp, severity="E")


def test_all_zero_classified_counts_do_not_divide_by_zero():
    inp = replace_approach(BASE, volumes_pcu=None, volumes_classified={"T": {"CAR": 0}})
    assert "pcu_validity" not in codes(inp)
