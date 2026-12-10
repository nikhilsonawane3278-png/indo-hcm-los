"""Chapter 8 Step G: PDF and Excel reports from the stored record, export log, Chapter 6 unchanged."""

from __future__ import annotations

import io

import pytest
from openpyxl import load_workbook

from indo_hcm.reports import charts as report_charts
from indo_hcm.reports.model_ch08 import build
from indo_hcm.services import report_ch08, report_service
from indo_hcm.services import unsignalized as svc


@pytest.fixture
def saved(db_path):
    return svc.calculate(svc.preset_form("8.6.2")).analysis_id


def test_document_from_stored_record(saved, db_path):
    doc = report_ch08.document(saved, with_images=False)
    assert doc.title.startswith("Indo-HCM 2017 Chapter 8 analysis")
    assert doc.subject == "Indo-HCM 2017 Chapter 8 calculation report"
    assert len(doc.summary_tables) == 2 and len(doc.summary_weights) == 2
    moves = doc.summary_tables[1]
    rec = svc.open_saved(saved)
    assert [r[0] for r in moves.rows] == [m["movement"] for m in rec["outputs"]["movements"]]
    assert [r[-1] for r in moves.rows] == [m["vc_ratio"] for m in rec["outputs"]["movements"]]
    assert len(doc.steps) == len(rec["steps"])
    assert doc.policy_table.title == "Interpretation settings S8-1 to S8-14" and len(doc.policy_table.rows) == 14
    assert all(r[0].startswith("E8-") for r in doc.errata_table.rows) and doc.errata_table.rows
    assert all("Ch. 8" in r[0] for r in doc.references_table.rows)
    assert doc.chart_note == "Chart images were not requested for this report."


def test_context_refuses_unknown_and_chapter_6_records(saved, db_path):
    with pytest.raises(report_service.ReportError):
        report_ch08.context(9999)
    from indo_hcm.services import analysis_service, examples
    ch6 = examples.preset_form("6.10.1")
    aid6 = analysis_service.calculate(ch6["form"], ch6["policy"]).analysis_id
    with pytest.raises(report_service.ReportError):
        report_ch08.context(aid6)


def test_export_writes_logs_and_names_files(saved, db_path):
    files = report_ch08.export_both(saved, with_images=False)
    assert files["pdf"]["data"][:5] == b"%PDF-"
    assert files["pdf"]["file_name"].startswith(f"indo_hcm_ch8_analysis_{saved}_")
    wb = load_workbook(io.BytesIO(files["xlsx"]["data"]))
    assert wb.sheetnames == ["Summary", "Inputs", "Steps", "Warnings & Errata", "References"]
    assert wb["Steps"].max_row - 1 == len(svc.open_saved(saved)["steps"])
    logged = report_service.list_exports(saved)
    assert {e["format"] for e in logged} == {"pdf", "xlsx"}
    with pytest.raises(ValueError):
        report_ch08.export(saved, "docx")


def test_figures_plot_stored_values(saved, db_path):
    data = svc.chart_data(svc.open_saved(saved)["outputs"])
    figs = report_charts.figures_ch08(data)
    assert set(figs) == {"vc", "capacity"}
    assert list(figs["vc"].data[0].y) == [m["x"] for m in data["movements"]]
    assert [t.name for t in figs["capacity"].data] == ["Demand v", "Capacity c (Eq. 8.14)"]
    assert report_charts.figures_ch08({"movements": [], "vc_bands": data["vc_bands"]}) == {}


def test_report_with_no_computed_movement(db_path):
    ctx = {"analysis": {"id": 1, "title": "t", "created_at": "x", "status": "ok", "engine_version": "v",
                        "data_version": "d", "parent_id": None},
           "outputs": {"movements": [], "critical_movement": None, "critical_vc": None, "critical_los": None,
                       "intersection_los_note": "n", "method": "m", "interpretations": {}},
           "form": svc.blank_form(), "policy_rows": [], "steps": [], "warnings": [], "errata": [],
           "labels": {"classes": svc.CLASS_LABELS, "config": svc.CONFIG_LABELS, "base": svc.base_conditions()},
           "method_notes": [], "generated_at": "now"}
    doc = build(ctx)
    assert "no movement computed" in doc.subtitle
