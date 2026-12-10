"""Step E: services layer (form model, settings, analysis, history) with a temporary SQLite file."""

from __future__ import annotations

import copy
import sqlite3
from contextlib import closing

import pytest

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.policy import APPROVED_DEFAULT, OPTIONS, Chapter6Policy
from indo_hcm.refdata import registry
from indo_hcm.services import analysis_service as A
from indo_hcm.services import examples, history_service, settings_service
from indo_hcm.services import signalized_form as sf


def ex(key):
    return copy.deepcopy(examples.preset_form(key))


# --- presets are the validated Step D inputs ------------------------------------------------

@pytest.mark.parametrize("key,build", [("6.10.1", examples.example_1), ("6.10.2", examples.example_2)])
def test_preset_form_builds_exactly_the_validated_input(key, build):
    assert sf.build_input(ex(key)["form"]) == build()


@pytest.mark.parametrize("key,delay,los", [("6.10.1", 47.7, "C"), ("6.10.2", 36.4, "B")])
def test_preset_reproduces_step_d_result(db_path, key, delay, los):
    p = ex(key)
    out = A.calculate(p["form"], p["policy"])
    assert out.ok and round(out.summary["intersection"]["delay"], 1) == delay
    assert out.summary["intersection"]["los"] == los


def test_preset_uses_the_example_volume_convention_only():
    p = ex("6.10.1")
    assert p["policy"] == Chapter6Policy(volume_basis="example_convention").as_dict()
    assert settings_service.changed_from_default(p["policy"]) == {"S1 volume_basis": "example_convention"}


def test_preset_notes_name_errata():
    for key in examples.PRESETS:
        notes = ex(key)["notes"]
        assert notes and all("E6-" in n["note"] for n in notes.values())


# --- form model -----------------------------------------------------------------------------

def test_blank_form_prefills_g_as_G_minus_amber():
    form = sf.blank_form()
    p1 = form["phases"][0]
    assert form["approaches"][0]["groups"][0]["effective_green"] == p1["green"] - p1["amber"]


def test_prefill_needs_exactly_one_known_phase():
    form = sf.blank_form()
    assert sf.prefill_g(form, {"phases": ["P1", "P2"]}) is None
    assert sf.prefill_g(form, {"phases": ["P9"]}) is None
    form["approaches"][0]["groups"][0]["effective_green"] = 5.0
    assert sf.prefill_all_effective_greens(form, only_blank=True)["approaches"][0]["groups"][0][
        "effective_green"] == 5.0
    assert sf.prefill_all_effective_greens(form)["approaches"][0]["groups"][0]["effective_green"] == 22.0


def test_input_to_form_round_trip_for_classified_volumes():
    form = ex("6.10.1")["form"]
    a = form["approaches"][0]
    a["volume_mode"] = "classified"
    a["volumes_classified"]["T"].update({"CAR": 500.0, "TW": 300.0})
    inp = sf.build_input(form)
    assert inp.approaches[0].volumes_pcu is None
    assert dict(inp.approaches[0].volumes_classified) == {"T": {"CAR": 500.0, "TW": 300.0}}
    assert sf.build_input(sf.input_to_form(inp)) == inp


def test_zero_volumes_are_dropped_not_invented():
    form = ex("6.10.1")["form"]
    assert dict(sf.build_input(form).approaches[0].volumes_pcu) == {"T": 935.0}


def test_blank_required_number_is_a_form_error():
    form = ex("6.10.1")["form"]
    form["cycle_length"] = None
    form["approaches"][0]["width"] = "abc"
    with pytest.raises(sf.FormError) as e:
        sf.build_input(form)
    assert {p["field"] for p in e.value.problems} == {"Cycle length C", "Approach width w"}
    issues = A.check(form)
    assert all(i.severity == "E" and i.code == "form" for i in issues) and len(issues) == 2
    out = A.calculate(form, save=False)
    assert not out.ok and out.errors


def test_optional_blanks_stay_blank():
    inp = sf.build_input(ex("6.10.1")["form"])
    assert inp.analysis_period is None and inp.lost_time is None
    assert all(g.wr is None for a in inp.approaches for g in a.groups)


def test_suggest_groups_follows_table_6_4():
    a = sf.new_approach("NB")
    assert sf.suggest_groups(a) == [("L", "T", "R")]
    a.update(exclusive_left_lane=True, exclusive_right_lane=True)
    assert sf.suggest_groups(a) == [tuple(g) for g in registry.get("R6-12").by_key()["EXCL_L__T__EXCL_R"].groups]
    a.update(exclusive_left_lane=False, exclusive_right_lane=True)
    assert sf.suggest_groups(a) is None
    a.update(exclusive_right_lane=False, exclusive_right_phase=True)
    assert sf.suggest_groups(a) == [("L", "T"), ("R",)]


def test_hints_come_from_the_registry():
    h = sf.manual_hints()
    assert h["analysis_period"]["value"] == registry.get("R6-04").printed
    assert h["rt_width"]["value"] == registry.get("R6-08c").printed
    assert [c["key"] for c in sf.vehicle_classes()] == list(registry.get("R6-02").by_key())
    assert [x["key"] for x in sf.land_uses()] == list(registry.get("R6-07").columns)


# --- settings -------------------------------------------------------------------------------

def test_settings_cover_s1_to_s12_with_approved_defaults():
    specs = settings_service.setting_specs()
    assert {s.setting_id for s in specs} == {f"S{i}" for i in range(1, 13)}
    assert {s.key: s.default for s in specs} == APPROVED_DEFAULT.as_dict()
    for s in specs:
        assert s.options == OPTIONS[s.key] and set(s.labels) == set(s.options) and s.description


def test_make_policy_defaults_and_rejections():
    assert settings_service.make_policy(None) == APPROVED_DEFAULT
    assert settings_service.make_policy({"los_boundary": "better"}).los_boundary == "better"
    with pytest.raises(ValueError):
        settings_service.make_policy({"no_such": "x"})
    with pytest.raises(ValueError):
        settings_service.make_policy({"volume_basis": "hcm2010"})


def test_named_policy_saved_in_sqlite(db_path):
    pid = settings_service.save_named_policy("Comparison", {"delay_capacity": "intersection"})
    rows = settings_service.list_named_policies()
    assert rows[0]["id"] == pid and rows[0]["policy"]["delay_capacity"] == "intersection"
    assert rows[0]["policy"] == Chapter6Policy(delay_capacity="intersection").as_dict()


# --- check and calculate --------------------------------------------------------------------

def test_check_reports_engine_issues_with_scope():
    form = ex("6.10.1")["form"]
    form["name"] = ""
    form["approaches"][1]["phf"] = 1.5
    codes = {(i.severity, i.code, i.scope) for i in A.check(form)}
    assert ("E", "name", "intersection") in codes and ("E", "phf", "approach WB") in codes
    assert ("W", "L_blank", "intersection") in codes


def test_check_depends_on_settings():
    form = ex("6.10.1")["form"]
    form["approaches"][0]["groups"][0]["effective_green"] = None
    assert "g" in {i.code for i in A.check(form)}
    assert "g" not in {i.code for i in A.check(form, {"effective_green": "G_minus_amber"})}


def test_input_errors_block_and_nothing_is_saved(db_path):
    form = ex("6.10.1")["form"]
    form["cycle_length"] = 0.0
    out = A.calculate(form)
    assert not out.ok and out.analysis_id is None and "cycle" in {i.code for i in out.errors}
    assert history_service.list_saved() == []


def test_calculation_stop_e6_18_is_reported_not_saved(db_path):
    form = ex("6.10.1")["form"]
    form["approaches"][0]["volumes_pcu"]["T"] = 1000.0
    form["approaches"][0]["groups"][0]["initial_queue"] = 500.0
    out = A.calculate(form, settings_service.approved_default())
    assert not out.ok and any("E6-18" in i.errata for i in out.errors)
    assert history_service.list_saved() == []


def test_calculate_without_saving(db_path):
    p = ex("6.10.1")
    out = A.calculate(p["form"], p["policy"], save=False)
    assert out.ok and out.analysis_id is None
    assert history_service.list_saved() == []


def test_summary_matches_engine_unrounded(db_path):
    p = ex("6.10.2")
    out = A.calculate(p["form"], p["policy"], save=False)
    res = analyze(examples.example_2(), examples.EXAMPLE_POLICY)
    assert out.summary["intersection"]["delay"] == res.intersection.delay
    assert [g["delay"] for g in out.summary["groups"]] == [g.delay for g in res.groups]
    assert out.summary["step_count"] == len(res.trace.steps)
    assert out.summary["refdata_version"] == registry.REFDATA_VERSION


def test_saved_record_holds_trace_warnings_policy_and_versions(db_path):
    p = ex("6.10.2")
    out = A.calculate(p["form"], p["policy"], title="Ex 2")
    res = analyze(examples.example_2(), examples.EXAMPLE_POLICY)
    with closing(sqlite3.connect(db_path)) as c:
        row = c.execute("SELECT title, los, status, data_version FROM analyses WHERE id = ?",
                        (out.analysis_id,)).fetchone()
        steps = c.execute("SELECT COUNT(*), SUM(is_final) FROM calculation_steps WHERE analysis_id = ?",
                          (out.analysis_id,)).fetchone()
        codes = {r[0] for r in c.execute("SELECT code FROM analysis_warnings WHERE analysis_id = ? AND "
                                         "level = 'warning'", (out.analysis_id,))}
    assert row == ("Ex 2", "B", "warning", registry.REFDATA_VERSION)
    assert steps == (len(res.trace.steps), sum(s.is_final for s in res.trace.steps))
    assert codes == {i.code for i in res.warnings}


def test_reopen_and_recalculate_gives_identical_outputs(db_path):
    p = ex("6.10.1")
    first = A.calculate(p["form"], p["policy"])
    rec = history_service.open_saved(first.analysis_id)
    assert rec["form"] == p["form"] and rec["policy"] == p["policy"]
    again = A.calculate(rec["form"], rec["policy"], parent_id=first.analysis_id)
    assert again.summary == first.summary == rec["outputs"]
    listed = history_service.list_saved()
    assert [r["id"] for r in listed] == [again.analysis_id, first.analysis_id]
    assert listed[0]["parent_id"] == first.analysis_id


def test_history_delete_and_missing(db_path):
    p = ex("6.10.1")
    aid = A.calculate(p["form"], p["policy"]).analysis_id
    assert history_service.open_saved(aid)["step_count"] > 0
    assert history_service.delete_saved(aid)
    assert history_service.open_saved(aid) is None


def test_zero_volume_approach_is_an_input_error_not_a_crash(db_path):
    """Found in Step F: a blank form approach with no volume made Eq. 6.15 divide by zero."""
    form = sf.blank_form()
    form["name"] = "Zero"
    assert "vol_zero" in {i.code for i in A.check(form) if i.severity == "E"}
    out = A.calculate(form)
    assert not out.ok and "vol_zero" in {i.code for i in out.errors} and history_service.list_saved() == []


def test_unexpected_arithmetic_stop_is_reported(db_path, monkeypatch):
    def boom(*a, **k):
        raise ZeroDivisionError("division by zero")
    monkeypatch.setattr(A, "analyze", boom)
    out = A.calculate(ex("6.10.1")["form"])
    assert not out.ok and out.errors[0].code == "arithmetic" and history_service.list_saved() == []
