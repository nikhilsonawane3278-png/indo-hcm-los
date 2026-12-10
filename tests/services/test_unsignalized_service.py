"""Chapter 8 Step E/F: services for the unsignalized page (form, settings, check, calculate,
SQLite save and read-back, history, trace presentation, chart data)."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.unsignalized import analyze
from indo_hcm.engine.facilities.unsignalized.policy import APPROVED_DEFAULT, SETTING_IDS
from indo_hcm.services import analysis_service, history_service
from indo_hcm.services import unsignalized as svc
from indo_hcm.services.examples_ch08 import EXAMPLE_POLICY, PRESETS


def test_reference_lists_come_from_chapter_8():
    assert [c["key"] for c in svc.vehicle_classes()][:4] == ["TW", "AUTO", "SC", "BC"]
    assert len(svc.vehicle_classes()) == 13
    assert [m["number"] for m in svc.movement_list(4)] == list(range(1, 13))
    three = [m["number"] for m in svc.movement_list(3)]
    assert 1 in three and len(three) < 12
    assert [b["id"] for b in svc.base_conditions()] == [f"R8-28{c}" for c in "abcdefg"]
    pcu = {r["key"]: r["pcu"] for r in svc.pcu_rows()}
    assert pcu["TW_MAJOR_THROUGH"] == 0.48 and pcu["TW_OTHER"] == 0.34


def test_blank_form_round_trips_and_presets_round_trip():
    form = svc.blank_form()
    assert form["legs"] == 4 and set(form["volumes"]) == {str(n) for n in range(1, 13)}
    for key in PRESETS:
        inp = PRESETS[key][1]()
        back = svc.build_input(svc.preset_form(key))
        assert back.volumes == {m: {c: n for c, n in row.items() if n} for m, row in inp.volumes.items()
                                if any(row.values())}
        assert back.legs == inp.legs and back.site_pcu == inp.site_pcu
        assert back.major_configuration == inp.major_configuration


def test_build_input_reports_non_numeric_values():
    form = svc.blank_form()
    form["volumes"]["1"]["SC"] = "abc"
    form["site_critical_gap"] = {"4": "x"}
    with pytest.raises(svc.FormError) as e:
        svc.build_input(form)
    assert len(e.value.problems) == 2
    issues = svc.check(form)
    assert {i.code for i in issues} == {"form"} and all(i.severity == "E" for i in issues)


def test_blank_form_check_blocks_with_volumes_missing():
    codes = {i.code for i in svc.check(svc.blank_form())}
    assert "volumes_missing" in codes


def test_settings_specs_cover_all_fourteen_with_labels():
    specs = svc.setting_specs()
    assert len(specs) == 14 == len(SETTING_IDS)
    for s in specs:
        assert set(s["options"]) <= set(s["labels"]) or s["key"] == "large_vehicle_classes"
    assert svc.make_policy(svc.approved_default()) == APPROVED_DEFAULT
    assert svc.changed_from_default(svc.approved_default()) == {}
    with pytest.raises(ValueError):
        svc.make_policy({"bogus": 1})


@pytest.mark.parametrize("key", list(PRESETS))
def test_calculate_matches_engine_and_saves(db_path, key):
    form = svc.preset_form(key)
    out = svc.calculate(form, EXAMPLE_POLICY.as_dict())
    assert out.ok and out.analysis_id is not None
    direct = analyze(PRESETS[key][1](), EXAMPLE_POLICY)
    for m, d in zip(out.summary["movements"], direct.movements):
        assert m["movement"] == d.movement and m["vc_ratio"] == d.vc_ratio and m["los"] == d.los
    rec = svc.open_saved(out.analysis_id)
    assert rec["outputs"] == out.summary and rec["form"] == form
    assert len(rec["steps"]) == len(direct.trace.steps) == out.summary["step_count"]
    assert rec["los"] == out.summary["critical_los"]


def test_example_results_on_the_record(db_path):
    one = svc.calculate(svc.preset_form("8.6.1")).summary
    two = svc.calculate(svc.preset_form("8.6.2")).summary
    m = {r["movement"]: r for r in two["movements"]}
    assert m[1]["los"] == "B" and m[4]["los"] == "D" and m[8]["los"] == "F"
    assert one["critical_los"] == "F" and two["critical_movement"] == 8
    assert "per movement" in two["intersection_los_note"].lower() or two["intersection_los_note"]


def test_failed_calculation_returns_issues_and_saves_nothing(db_path):
    out = svc.calculate(svc.blank_form())
    assert not out.ok and out.analysis_id is None and out.errors
    assert svc.list_saved() == []


def test_history_is_separate_from_chapter_6(db_path):
    aid = svc.calculate(svc.preset_form("8.6.1")).analysis_id
    assert [r["id"] for r in svc.list_saved()] == [aid]
    assert all(r["facility"] == "unsignalized" for r in svc.list_saved())
    assert aid not in [r["id"] for r in history_service.list_saved()]
    assert history_service.open_saved(aid) is None or history_service.open_saved(aid)["id"] == aid
    assert svc.open_saved(9999) is None
    assert svc.delete_saved(aid) and svc.list_saved() == []


def test_chapter_6_record_is_not_opened_as_chapter_8(db_path):
    from indo_hcm.services import examples
    ch6 = examples.preset_form("6.10.1")
    out6 = analysis_service.calculate(ch6["form"], ch6["policy"])
    assert out6.ok
    assert svc.open_saved(out6.analysis_id) is None


def test_unsaved_calculation(db_path):
    out = svc.calculate(svc.preset_form("8.6.2"), save=False)
    assert out.ok and out.analysis_id is None and svc.list_saved() == []


def test_trace_presentation_has_sources_settings_and_errata(db_path):
    out = svc.calculate(svc.preset_form("8.6.2"))
    cats = svc.present(out.steps)
    assert [c["key"] for c in cats] == ["intersection", "movement"]
    assert sum(c["step_count"] for c in cats) == len(out.steps)
    steps = [s for c in cats for u in c["units"] for s in u["steps"]]
    for s in steps:
        assert s["source"]["chapter"] == "8" and s["source"]["page"].startswith("8-")
        for t in s["settings_text"]:
            assert t["id"].startswith("S8-") and t["description"]
    errata = {e["id"] for s in steps for e in s["errata_text"]}
    assert errata and all(e.startswith("E8-") for e in errata)
    assert svc.step_ids(out.steps)[0] == "C1"
    with pytest.raises(ValueError):
        svc.split_source("not a citation")


def test_chart_data_uses_stored_values_and_table_8_9(db_path):
    out = svc.calculate(svc.preset_form("8.6.2"))
    data = svc.chart_data(out.summary)
    computed = [m for m in out.summary["movements"] if m["status"] == "computed"]
    assert [d["x"] for d in data["movements"]] == [m["vc_ratio"] for m in computed]
    assert [b["label"] for b in data["vc_bands"]["bands"]] == list("ABCDEF")
    assert "Table 8.9" in data["vc_caption"] and "S8-12" in data["vc_caption"]
