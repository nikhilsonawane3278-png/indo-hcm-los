"""Shared services, reports and page for the chapters built after Chapter 8, run for every registered
chapter spec and every worked-example preset."""

from __future__ import annotations

import io
from pathlib import Path

import pytest
from openpyxl import load_workbook
from streamlit.testing.v1 import AppTest

from indo_hcm.services import facilities as F
from indo_hcm.services import report_generic, report_service

F.spec("multilane")  # registers every spec
KEYS = sorted(F.SPECS)
CASES = [(k, p) for k in KEYS for p in F.SPECS[k].presets]
APP = Path(__file__).resolve().parents[2] / "src" / "indo_hcm" / "app"
PAGES = {sp.key: next(APP.glob(f"pages/{sp.chapter:02d}_*.py")) for sp in F.SPECS.values()}


@pytest.mark.parametrize("key", KEYS)
def test_spec_is_consistent(key):
    sp = F.SPECS[key]
    assert sp.facility == key and sp.sub_type == f"ch{sp.chapter}"
    for s in F.setting_specs(sp):
        assert s["default"] in s["options"] and s["description"]
    assert F.make_policy(sp, F.approved_default(sp)) == sp.policy_cls()
    with pytest.raises(ValueError):
        F.make_policy(sp, {"no_such_setting": 1})
    blank = F.blank_form(sp)
    assert any(i.severity == "E" for i in F.check(sp, blank)) or sp.presets == {}


@pytest.mark.parametrize("key,preset", CASES)
def test_preset_round_trip_calculate_and_read_back(db_path, key, preset):
    sp = F.SPECS[key]
    form = F.preset_form(sp, preset)
    assert F.build_input(sp, form) == F.build_input(sp, F.input_to_form(sp, F.build_input(sp, form)))
    out = F.calculate(sp, form)
    assert out.ok, out.error
    direct = sp.analyze(sp.presets[preset][1](), sp.policy_cls())
    assert out.summary["los"] == direct.los and out.summary["values"] == F.summarise(direct)["values"]
    rec = F.open_saved(sp, out.analysis_id)
    assert rec["outputs"] == out.summary and rec["form"] == form and len(rec["steps"]) == len(direct.trace.steps)
    cats = F.present(sp, rec["steps"])
    assert sum(c["step_count"] for c in cats) == len(rec["steps"])
    for c in cats:
        for u in c["units"]:
            for s in u["steps"]:
                assert s["source"]["chapter"] == str(sp.chapter)
                assert all(t["id"] in sp.policy_cls.DESCRIPTIONS for t in s["settings_text"])
                assert all(e["id"].startswith(f"E{sp.chapter}-") for e in s["errata_text"])
    for c in F.chart_data(sp, rec["outputs"]):
        assert len(c["labels"]) == len(c["values"])


@pytest.mark.parametrize("key", KEYS)
def test_history_and_isolation(db_path, key):
    sp = F.SPECS[key]
    pid = next(iter(sp.presets))
    aid = F.calculate(sp, F.preset_form(sp, pid)).analysis_id
    assert [r["id"] for r in F.list_saved(sp)] == [aid]
    for other in KEYS:
        if other != key:
            assert F.open_saved(F.SPECS[other], aid) is None and F.list_saved(F.SPECS[other]) == []
    assert F.delete_saved(sp, aid) and F.list_saved(sp) == []
    assert F.open_saved(sp, 999) is None and not F.delete_saved(sp, 999)


@pytest.mark.parametrize("key", KEYS)
def test_form_errors_and_failed_calculation(db_path, key):
    sp = F.SPECS[key]
    form = F.preset_form(sp, next(iter(sp.presets)))
    num = next(f for f in sp.fields if f.kind == "number" and f.key in form
               and all(form.get(k) in v for k, v in f.show_if.items()))
    form[num.key] = "abc"
    assert [i.code for i in F.check(sp, form)] == ["form"]
    out = F.calculate(sp, form)
    assert not out.ok and out.analysis_id is None and F.list_saved(sp) == []


@pytest.mark.parametrize("key", KEYS)
def test_reports(db_path, key):
    sp = F.SPECS[key]
    aid = F.calculate(sp, F.preset_form(sp, next(iter(sp.presets)))).analysis_id
    doc = report_generic.document(sp, aid, with_images=False)
    assert doc.title.startswith(f"Indo-HCM 2017 Chapter {sp.chapter} analysis")
    assert len(doc.policy_table.rows) == len(sp.policy_cls.OPTIONS)
    assert all(r[0].startswith(f"E{sp.chapter}-") for r in doc.errata_table.rows)
    assert len(doc.steps) == len(F.open_saved(sp, aid)["steps"])
    files = report_generic.export_both(sp, aid, with_images=False)
    assert files["pdf"]["data"][:5] == b"%PDF-"
    assert files["pdf"]["file_name"].startswith(f"indo_hcm_ch{sp.chapter}_analysis_{aid}_")
    wb = load_workbook(io.BytesIO(files["xlsx"]["data"]))
    assert wb["Steps"].max_row - 1 == len(doc.steps)
    assert {e["format"] for e in report_service.list_exports(aid)} == {"pdf", "xlsx"}
    with pytest.raises(report_service.ReportError):
        report_generic.context(sp, 9999)


@pytest.mark.parametrize("key", KEYS)
def test_page_loads_example_calculates_and_reports(db_path, key):
    sp = F.SPECS[key]
    at = AppTest.from_file(str(PAGES[key]), default_timeout=120).run()
    assert not at.exception
    assert at.title[0].value == sp.title
    pid = next(iter(sp.presets))
    at.selectbox(key=f"{key}_preset_choice").set_value(pid).run()
    at.button(key=f"{key}_btn_load").click().run()
    assert not at.exception and not at.button(key=f"{key}_btn_calc").disabled
    at.button(key=f"{key}_btn_calc").click().run()
    assert not at.exception
    rec = F.list_saved(sp)[0]
    assert {m.label: m.value for m in at.metric}["LOS"] == (rec["los"] or "-")
    at.button(key=f"{key}_btn_reports").click().run()
    assert not at.exception
    assert any(f"indo_hcm_ch{sp.chapter}_analysis_" in c.value for c in at.caption)
    at.selectbox(key=f"{key}_saved_choice").set_value(rec["id"]).run()
    at.button(key=f"{key}_btn_open").click().run()
    assert not at.exception and any(f"Opened saved analysis #{rec['id']}" in i.value for i in at.info)
