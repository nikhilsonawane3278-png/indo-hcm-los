"""Step G: download buttons on the Chapter 6 results view (AppTest)."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from indo_hcm.services import report_service

PAGE = str(Path(__file__).resolve().parents[2] / "src" / "indo_hcm" / "app" / "pages"
           / "06_Signalized_Intersections.py")


def run(db_path, save=True):
    at = AppTest.from_file(PAGE, default_timeout=120).run()
    if not save:
        at.checkbox(key="save_flag").uncheck().run()
    at.button(key="btn_load_example").click().run()
    at.button(key="btn_calculate").click().run()
    assert not at.exception
    return at


def test_prepare_reports_gives_two_downloads_and_logs_them(db_path, monkeypatch):
    from indo_hcm.reports import charts
    monkeypatch.setattr(charts, "to_png", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("skip images")))
    at = run(db_path)
    assert [t.label for t in at.tabs][-1] == "Reports"
    at.button(key="btn_reports").click().run()
    assert not at.exception
    labels = [el.proto.label for el in at.get("download_button")]
    assert labels == ["Download PDF report", "Download Excel report"]
    logged = report_service.list_exports(1)
    assert [e["format"] for e in logged] == ["pdf", "xlsx"]
    assert all(Path(e["file_path"]).is_file() for e in logged)


def test_unsaved_run_offers_no_report(db_path):
    at = run(db_path, save=False)
    assert not at.get("download_button")
    assert any("generated from the saved analysis only" in c.value for c in at.caption)
