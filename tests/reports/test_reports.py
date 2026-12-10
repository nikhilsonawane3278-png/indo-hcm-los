"""Step G: PDF (ReportLab) and Excel (OpenPyXL) reports built from the stored analysis."""

from __future__ import annotations

import copy
import io
import re
import sqlite3
from contextlib import closing

import pypdf
import pytest
from openpyxl import load_workbook

from indo_hcm.engine.policy import APPROVED_DEFAULT
from indo_hcm.refdata.registry import REFDATA_VERSION
from indo_hcm.reports import charts as report_charts
from indo_hcm.reports import excel_report, pdf_report
from indo_hcm.services import analysis_service as A
from indo_hcm.services import examples, history_service, report_service

from facilities.signalized.manual_examples import PRINTED_EX1, at_printed_precision, same

try:  # chart image export needs kaleido + a Chrome/Chromium
    import kaleido  # noqa: F401
    HAVE_KALEIDO = True
except ImportError:  # pragma: no cover
    HAVE_KALEIDO = False


def squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    path = str(tmp_path_factory.mktemp("rep") / "rep.db")
    ids = {}
    for key in examples.PRESETS:
        p = examples.preset_form(key)
        ids[key] = A.calculate(p["form"], p["policy"], db_path=path).analysis_id
    return path, ids


@pytest.fixture(scope="module")
def files(db):
    path, ids = db
    return {key: report_service.export_both(aid, db_path=path, with_images=(key == "6.10.1" and HAVE_KALEIDO))
            for key, aid in ids.items()}


def stored(db, key):
    path, ids = db
    return history_service.open_saved(ids[key], db_path=path)


def pdf_text(data: bytes) -> tuple[pypdf.PdfReader, str]:
    reader = pypdf.PdfReader(io.BytesIO(data))
    return reader, "\n".join(p.extract_text() for p in reader.pages)


def workbook(data: bytes):
    return load_workbook(io.BytesIO(data))


# --- generation and logging -----------------------------------------------------------------

@pytest.mark.parametrize("key", list(examples.PRESETS))
def test_both_files_generate_open_and_are_logged(db, files, key):
    path, ids = db
    pdf, xlsx = files[key]["pdf"], files[key]["xlsx"]
    assert pdf["data"].startswith(b"%PDF") and len(pypdf.PdfReader(io.BytesIO(pdf["data"])).pages) > 5
    assert workbook(xlsx["data"]).sheetnames == list(excel_report.SHEETS)
    logged = report_service.list_exports(ids[key], db_path=path)
    assert {(e["format"], e["file_path"]) for e in logged} == {("pdf", pdf["path"]), ("xlsx", xlsx["path"])}
    with open(pdf["path"], "rb") as f:
        assert f.read() == pdf["data"]


def test_unknown_analysis_and_format_are_rejected(db):
    path, ids = db
    with pytest.raises(report_service.ReportError):
        report_service.document(999, db_path=path, with_images=False)
    with pytest.raises(ValueError):
        report_service.export(ids["6.10.1"], "docx", db_path=path, with_images=False)


# --- PDF content ----------------------------------------------------------------------------

@pytest.mark.parametrize("key", list(examples.PRESETS))
def test_pdf_contains_every_step_and_citation(db, files, key):
    rec = stored(db, key)
    _, text = pdf_text(files[key]["pdf"]["data"])
    flat = squash(text)
    for s in rec["steps"]:
        assert squash(f"Step {s['seq']} · {s['step_id']} · {s['title']}") in flat, s["seq"]
        assert squash(s["source_ref"]) in flat
        assert squash(s["equation_id"]) in flat
    assert f"Step {len(rec['steps']) + 1} ·" not in text


@pytest.mark.parametrize("key", list(examples.PRESETS))
def test_pdf_header_policy_warnings_errata(db, files, key):
    rec = stored(db, key)
    _, text = pdf_text(files[key]["pdf"]["data"])
    flat = squash(text)
    assert squash(REFDATA_VERSION) in flat and squash(rec["engine_version"]) in flat
    for i in range(1, 13):
        assert re.search(rf"\bS{i}\b", text)
    assert squash("S1 volume_basis = example_convention (approved default: eq_6_1)") in flat
    for w in rec["warnings"]:
        if w["level"] == "warning":
            assert w["code"] in text
    for e in rec["outputs"]["errata_cited"]:
        assert e in text
    assert squash(rec["outputs"]["method"]) in flat


@pytest.mark.skipif(not HAVE_KALEIDO, reason="chart image export needs kaleido")
def test_pdf_embeds_both_chart_images(files):
    reader, text = pdf_text(files["6.10.1"]["pdf"]["data"])
    images = [im for page in reader.pages for im in page.images]
    assert len(images) == 2
    assert "Table 6.7 LOS bands" in text and "Table 6.8 guide bands" in text


def test_chart_export_failure_is_stated_and_report_completes(db, monkeypatch):
    path, ids = db

    def fail(*a, **k):
        raise RuntimeError("no browser")
    monkeypatch.setattr(report_charts, "to_png", fail)
    doc = report_service.document(ids["6.10.1"], db_path=path)
    assert not doc.charts and "could not be produced" in doc.chart_note
    _, text = pdf_text(pdf_report.write(doc))
    assert "could not be produced" in text


# --- Excel content --------------------------------------------------------------------------

@pytest.mark.parametrize("key", list(examples.PRESETS))
def test_excel_steps_sheet_is_the_stored_trace(db, files, key):
    rec = stored(db, key)
    ws = workbook(files[key]["xlsx"]["data"])["Steps"]
    head = [c.value for c in ws[1]]
    assert head == excel_report.STEP_COLUMNS
    rows = list(ws.iter_rows(min_row=2, values_only=True))
    assert len(rows) == len(rec["steps"])
    col = {h: i for i, h in enumerate(head)}
    for row, s in zip(rows, rec["steps"]):
        assert (row[col["Seq"]], row[col["Step"]], row[col["Scope"]]) == (s["seq"], s["step_id"], s["scope"])
        assert row[col["Full citation"]] == s["source_ref"]
        assert row[col["Substituted"]] == s["substituted"] and row[col["Equation (LaTeX/text)"]] == s["equation_latex"]
        if isinstance(s["result"], float):
            # unrounded: openpyxl stores 16 significant digits (Excel itself keeps 15)
            assert row[col["Result"]] == pytest.approx(s["result"], rel=1e-15, abs=0)
        for part in ("Chapter", "Page", "Table/Equation"):
            assert row[col[part]] not in (None, "", "-")
        assert row[col["Errata"]] == (", ".join(s["erratum_ids"]) or "-")


def _table(ws, title):
    """Rows of the table whose title cell is in column A (header row first)."""
    rows = list(ws.iter_rows(values_only=True))
    start = next(i for i, r in enumerate(rows) if r[0] == title)
    out = []
    for r in rows[start + 1:]:
        if r[0] is None:
            break
        out.append(r)
    return out


def test_excel_reproduces_example_1_printed_values(db, files):
    """Every printed Example 6.10.1 value, read back from the Excel Summary sheet (unrounded),
    matches the manual at printed precision, or equals the documented erratum correction."""
    ws = workbook(files["6.10.1"]["xlsx"]["data"])["Summary"]
    head, *rows = _table(ws, "Movement groups")
    col = {h: i for i, h in enumerate(head)}
    names = {"v": "v (PCU/h)", "w": "w (m)", "usf0": "USF0", "fbb": "fbb", "fbr": "fbr", "fis": "fis",
             "sf": "SF (PCU/h)", "g": "g (s)", "capacity": "c (PCU/h)", "g_over_c": "g/C", "x": "X",
             "delay": "d (s/PCU)", "los_delay": "LOS (6.7)"}
    by_group = {r[col["Group"]]: r for r in rows}
    inter = {r[0]: r[1] for r in _table(ws, "Intersection")[1:]}
    checked = 0
    for p in PRINTED_EX1:
        if p.quantity == "dI":
            value = inter["Intersection control delay dI (Eq. 6.16)"]
        elif p.quantity == "LOS_I":
            value = inter["Intersection LOS (Table 6.7)"]
        else:
            value = by_group[p.scope][col[names[p.quantity]]]
        got = at_printed_precision(value, p.printed)
        assert same(got, p.corrected if p.erratum else p.printed), (p.quantity, p.scope, got, p.printed)
        checked += 1
    assert checked == len(PRINTED_EX1) == 54


@pytest.mark.parametrize("key", list(examples.PRESETS))
def test_excel_inputs_policy_warnings_references(db, files, key):
    rec = stored(db, key)
    wb = workbook(files[key]["xlsx"]["data"])
    inputs = [r for r in wb["Inputs"].iter_rows(values_only=True)]
    flat = " ".join(str(v) for r in inputs for v in r if v is not None)
    assert rec["form"]["name"] in flat and "Cycle length C" in flat
    policy = _table(wb["Inputs"], "Interpretation settings S1-S12")
    assert [r[0] for r in policy[1:]] == [f"S{i}" for i in (1, 2, 3, 4, 5, 6, 7, 8, 8, 9, 10, 11, 12)]
    assert [r[3] for r in policy[1:]] == list(APPROVED_DEFAULT.as_dict().values())
    warn = _table(wb["Warnings & Errata"], "Validation warnings")
    assert {r[1] for r in warn[1:]} == {w["code"] for w in rec["warnings"] if w["level"] != "info"}
    errata = _table(wb["Warnings & Errata"], "Manual errata cited")
    assert set(rec["outputs"]["errata_cited"]) <= {r[0] for r in errata[1:]}
    assert all(r[5] for r in errata[1:])  # software handling given
    refs = {r[0] for r in _table(wb["References"], "Indo-HCM 2017 sources cited")[1:]}
    assert refs == {s["source_ref"] for s in rec["steps"]}


# --- built from the stored record -----------------------------------------------------------

def test_report_reads_the_database_not_the_screen(db):
    """Change the stored title directly in SQLite: the report follows the database."""
    path, ids = db
    p = examples.preset_form("6.10.1")
    aid = A.calculate(p["form"], p["policy"], db_path=path).analysis_id
    with closing(sqlite3.connect(path)) as c, c:
        c.execute("UPDATE analyses SET title = 'Edited in DB' WHERE id = ?", (aid,))
    doc = report_service.document(aid, db_path=path, with_images=False)
    assert "Edited in DB" in doc.title


def test_same_record_gives_same_content(db):
    path, ids = db
    a = report_service.document(ids["6.10.2"], db_path=path, with_images=False)
    b = report_service.document(ids["6.10.2"], db_path=path, with_images=False)
    strip = lambda d: [x for x in d.header if x[0] != "Report generated"]  # noqa: E731
    assert strip(a) == strip(b) and a.steps == b.steps and a.summary_tables == b.summary_tables


def test_unicode_and_formula_like_text_are_safe(tmp_path):
    path = str(tmp_path / "u.db")
    p = copy.deepcopy(examples.preset_form("6.10.1"))
    p["form"]["name"] = "=HYPERLINK(\"x\") junction"
    p["form"]["location"] = "Gachibowli – Hyderabad (w ≥ 7 m)"
    aid = A.calculate(p["form"], p["policy"], db_path=path).analysis_id
    files = report_service.export_both(aid, db_path=path, with_images=False)
    ws = workbook(files["xlsx"]["data"])["Inputs"]
    cell = next(c for r in ws.iter_rows() for c in r if c.value == p["form"]["name"])
    assert cell.data_type == "s"
    _, text = pdf_text(files["pdf"]["data"])
    assert "Gachibowli" in text and "Hyderabad" in text
