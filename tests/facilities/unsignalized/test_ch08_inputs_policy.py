"""Chapter 8 validation (E/W issues), interpretation settings and trace completeness."""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from indo_hcm.engine.facilities.unsignalized import analyze
from indo_hcm.engine.facilities.unsignalized import calculate as calc
from indo_hcm.engine.facilities.unsignalized.inputs import input_classes, validate
from indo_hcm.engine.facilities.unsignalized.policy import (
    DESCRIPTIONS, OPTIONS, SETTING_IDS, Chapter8Policy,
)
from indo_hcm.engine.validation import InputError
from indo_hcm.refdata import ch08_registry as registry

from .conftest import ALL_MET, VOLS, make

CALC = Path(calc.__file__).parent


def codes(inp, policy=None):
    return {(i.severity, i.code) for i in validate(inp, policy or Chapter8Policy())}


# --------------------------------------------------------------------------- policy
def test_default_policy_is_the_approved_one():
    p = Chapter8Policy()
    assert p.as_dict() == {"plv_units": "percent", "large_vehicle_set": "default", "gap_column": "SC",
                           "flv_values": "table_8_7", "plv_basis": "vehicles", "blank_cell": "error",
                           "non_base": "warn", "left_turn_rule": "text_pp_8_9_8_11", "plv_weights": "unweighted",
                           "tw_pcu": "by_movement", "heavy_class": "table_8_3_only", "los_boundary": "worse",
                           "lane_specific": "not_applied", "rank_impedance": "not_applied",
                           "large_vehicle_classes": ()}
    assert p.changed_from_default() == {}


def test_settings_cover_s8_1_to_s8_14_with_descriptions():
    assert sorted(set(SETTING_IDS.values()), key=lambda s: int(s[3:])) == [f"S8-{n}" for n in range(1, 15)]
    assert set(DESCRIPTIONS) == set(SETTING_IDS.values())
    assert set(OPTIONS) == set(SETTING_IDS)


def test_gap_column_options_are_table_columns():
    assert set(OPTIONS["gap_column"]) == set(registry.get("R8-17").columns)


@pytest.mark.parametrize("kw", [dict(plv_units="fraction"), dict(gap_column="CAR"), dict(left_turn_rule="x"),
                                dict(large_vehicle_set="user_selected"),
                                dict(large_vehicle_classes=("LCV",))])
def test_invalid_policy_rejected(kw):
    with pytest.raises(ValueError):
        Chapter8Policy(**kw)


def test_policy_is_independent_of_chapter_6():
    from indo_hcm.engine.policy import Chapter6Policy
    assert not set(Chapter6Policy().as_dict()) & {"plv_units", "gap_column", "left_turn_rule"}


# --------------------------------------------------------------------------- inputs
def test_input_classes_are_table_8_3_rows():
    assert input_classes() == ("TW", "AUTO", "SC", "BC", "LCV", "BUS", "TAT", "MAT", "TRAC", "TRAC_TRAILER", "CY",
                               "CY_RICK", "ADV")


def test_tw_wording_constant_matches_table_8_3():
    assert calc.TW_MAJOR_THROUGH_PRINTED in {e.applies_to_printed for e in registry.get("R8-03").entries}


def test_valid_input_has_no_issues():
    assert codes(make()) == set()


@pytest.mark.parametrize("kw,code", [
    (dict(legs=5), "legs"),
    (dict(major_configuration="SIX_LANE_DIVIDED"), "configuration"),
    (dict(volumes={}), "volumes_missing"),
    (dict(volumes={**VOLS, 13: {"SC": 1}}), "movement"),
    (dict(volumes={**VOLS, 1: {"HV": 3}}), "vehicle_class"),
    (dict(volumes={**VOLS, 1: {"SC": -1}}), "volume_negative"),
    (dict(volumes={**VOLS, 1: {"SC": 1.5}}), "volume_integer"),
    (dict(volumes={**VOLS, 1: {"SC": float("nan")}}), "volume_value"),
    (dict(legs=3), "three_leg_movement"),
    (dict(base_conditions={**ALL_MET, "R8-99": True}), "base_condition_key"),
    (dict(site_critical_gap={2: 3.0}), "site_tc_movement"),
    (dict(site_critical_gap={1: 0}), "site_tc_value"),
    (dict(site_pcu={"HV": 2.34}), "site_pcu_key"),
    (dict(site_pcu={"LCV": -1}), "site_pcu_value"),
])
def test_input_errors(kw, code):
    assert ("E", code) in codes(make(**kw))
    with pytest.raises(InputError):
        analyze(make(**kw))


def test_all_heavy_vehicles_class_refused_with_erratum():
    issue = next(i for i in validate(make(volumes={**VOLS, 1: {"HV": 3}}), Chapter8Policy())
                 if i.code == "vehicle_class")
    assert "E8-04" in issue.errata


def test_blank_column_is_error_on_two_lane():
    assert ("E", "blank_cell") in codes(make(major_configuration="TWO_LANE_UNDIVIDED"), Chapter8Policy(gap_column="LCV"))
    assert ("E", "blank_cell") not in codes(make(), Chapter8Policy(gap_column="LCV"))


def test_unknown_user_large_class():
    pol = Chapter8Policy(large_vehicle_set="user_selected", large_vehicle_classes=("HV",))
    assert ("E", "large_vehicle_class") in codes(make(), pol)


def test_non_base_warns_by_default_and_blocks_on_request():
    inp = make(base_conditions={**ALL_MET, "R8-28e": False})
    assert ("W", "non_base") in codes(inp)
    assert ("E", "non_base") in codes(inp, Chapter8Policy(non_base="block"))
    r = analyze(inp)
    w = next(i for i in r.issues if i.code == "non_base")
    assert "gradient" in w.message and "E8-21" in w.errata


def test_unconfirmed_base_conditions_warn():
    assert ("W", "base_unconfirmed") in codes(make(base_conditions={}))


def test_missing_movement_on_four_leg_warns():
    vols = {k: v for k, v in VOLS.items() if k != 12}
    assert ("W", "volume_not_given") in codes(make(volumes=vols))


# --------------------------------------------------------------------------- trace completeness
@pytest.fixture(scope="module")
def result():
    return analyze(make(lt3_channelized=False))


def test_every_step_cites_chapter_8_and_page(result):
    for s in result.trace.steps:
        assert "Ch. 8" in s.source and re.search(r"p\. 8-\d+", s.source), s
        assert s.step_id in {f"C{n}" for n in range(1, 13)}


def test_all_steps_c1_to_c12_present_for_each_analysed_movement(result):
    assert {s.step_id for s in result.trace.steps} == {f"C{n}" for n in range(1, 13)}
    for m in (1, 4, 7, 8, 10, 11):
        ids = [s.step_id for s in result.trace.steps if s.scope == f"movement {m}"]
        assert {"C4", "C5", "C6", "C7", "C8", "C9", "C10", "C11", "C12"} <= set(ids), m


def test_trace_refdata_ids_and_errata_are_chapter_8_only(result):
    for s in result.trace.steps:
        for rid in s.refdata_ids:
            registry.get(rid)
        assert all(e.startswith("E8-") and e in registry.ERRATA for e in s.errata)
        assert all(sid.startswith("S8-") for sid, _ in s.settings)


def test_final_values_marked(result):
    finals = [s.step_id for s in result.trace.steps if s.is_final]
    assert finals.count("C10") == finals.count("C11") == finals.count("C12") == 6


def test_result_metadata(result):
    assert result.refdata_version.startswith("ch08-")
    assert set(result.interpretations) == {f"S8-{n}" for n in range(1, 15)}
    assert {"E8-06", "E8-23", "E8-25", "E8-26"} <= set(result.errata_cited)
    assert "no intersection LOS" in result.intersection_los_note


def test_substitutions_reproduce_results(result):
    """The printed substitution ends with the stored result for every numeric step."""
    for s in result.trace.steps:
        if isinstance(s.result, float):
            assert s.substituted.endswith(calc.fmt(s.result)), s


# --------------------------------------------------------------------------- code rules
def test_chapter_8_calculation_has_no_manual_numbers():
    tree = ast.parse((CALC / "calculate.py").read_text(encoding="utf-8"))
    found = [(n.lineno, n.value) for n in ast.walk(tree) if isinstance(n, ast.Constant)
             and isinstance(n.value, (int, float)) and not isinstance(n.value, bool) and n.value not in (0, 1, 2, 100)]
    assert not found


def test_chapter_8_engine_uses_only_chapter_8_registry():
    for path in CALC.glob("*.py"):
        text = path.read_text(encoding="utf-8")
        assert "refdata import registry" not in text and "ch06" not in text and "signalized." not in text.replace(
            "unsignalized.", "")
