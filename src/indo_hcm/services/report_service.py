"""Build PDF / Excel reports for a stored analysis and log each export (Architecture doc, Section 4.4).

Reports are generated only from the record saved in SQLite: never from what is on screen. The
context handed to reports.model is assembled from that record plus fixed text from the reference
data (setting descriptions, erratum register, band tables), so the same record always gives the
same report content.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from indo_hcm.reports import charts as report_charts
from indo_hcm.reports import excel_report, pdf_report
from indo_hcm.reports.model import ReportDocument, build
from indo_hcm.services import trace_service
from indo_hcm.services.settings_service import setting_specs
from indo_hcm.services.signalized_form import manual_hints, vehicle_classes
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection, default_path

MIME = {"pdf": "application/pdf",
        "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
METHOD_NOTES = [
    "Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 6 only. No equation, coefficient, PCU value or LOS "
    "threshold from any other manual is used.",
    "Where the manual is unclear, the interpretation setting used (S1-S12) is printed on each step it affects. "
    "Manual printing errors and inconsistencies are listed by erratum id (E6-01 to E6-22) and never corrected "
    "silently.",
    "This report is generated from the analysis as saved in the database, not from the screen.",
]


class ReportError(LookupError):
    pass


def figures(chart_data: dict[str, Any]) -> dict[str, Any]:
    """The Plotly figures for the results view (the same ones the PDF embeds as images)."""
    return report_charts.figures(chart_data)


def _policy_rows(policy: dict[str, str]) -> list[dict[str, Any]]:
    return [{"id": s.setting_id, "key": s.key, "value": policy[s.key], "label": s.labels[policy[s.key]],
             "default": s.default, "changed": policy[s.key] != s.default, "description": s.description}
            for s in setting_specs()]


def _chart_images(outputs: dict[str, Any], with_images: bool) -> tuple[list[dict[str, Any]], str]:
    data = trace_service.chart_data(outputs)
    figs = report_charts.figures(data)
    specs = []
    if "delay" in figs:
        specs.append(("Control delay by movement group with Table 6.7 LOS bands", figs["delay"],
                      data["delay_caption"]))
    specs.append(("Degree of saturation X against capacity with Table 6.8 guide bands", figs["vc"],
                  data["vc_caption"]))
    note = "" if data["breakdown_available"] else data["breakdown_missing_note"]
    if not with_images:
        return [], "Chart images were not requested for this report."
    try:
        images = [{"title": t, "png": report_charts.to_png(f), "caption": c} for t, f, c in specs]
    except Exception as exc:  # image export needs kaleido and a Chrome/Chromium; the report still completes
        return [], (f"Chart images could not be produced on this computer ({type(exc).__name__}: {exc}). "
                    "The same values are in the results tables. Install the 'kaleido' package (and Chrome) "
                    "to include the charts.")
    return images, note


def context(analysis_id: int, db_path: str | None = None, with_images: bool = True) -> dict[str, Any]:
    """Everything the report shows, from the stored record only."""
    with connection(db_path) as conn:
        rec = repository.get_analysis(conn, analysis_id)
        if rec is None:
            raise ReportError(f"Analysis #{analysis_id} is not in the database.")
        project = repository.get_project(conn, rec.project_id) if rec.project_id else None
    steps = [trace_service.present_step({**s.__dict__, "inputs": s.inputs, "settings": s.settings,
                                         "refdata_ids": list(s.refdata_ids), "erratum_ids": list(s.erratum_ids)})
             for s in rec.steps]
    warnings = [w.__dict__ for w in rec.warnings if w.level != "info"]
    cited = set(rec.outputs.get("errata_cited", [])) | {e for s in rec.steps for e in s.erratum_ids} \
        | {e for w in rec.warnings for e in w.erratum_ids}
    charts, note = _chart_images(rec.outputs, with_images)
    return {
        "analysis": {"id": rec.id, "title": rec.title, "created_at": rec.created_at, "status": rec.status,
                     "engine_version": rec.engine_version, "data_version": rec.data_version,
                     "parent_id": rec.parent_id},
        "project": project, "form": rec.inputs, "outputs": rec.outputs, "policy_rows": _policy_rows(rec.policy),
        "steps": steps, "warnings": warnings,
        "errata": [trace_service.erratum_text(e) for e in sorted(cited, key=lambda x: int(x.split("-")[1]))],
        "hints": manual_hints(), "class_labels": {c["key"]: c["label"] for c in vehicle_classes()},
        "method_notes": METHOD_NOTES, "charts": charts, "chart_note": note,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def document(analysis_id: int, db_path: str | None = None, with_images: bool = True) -> ReportDocument:
    return build(context(analysis_id, db_path, with_images))


def exports_dir(db_path: str | None = None) -> Path:
    path = db_path or default_path()
    base = Path(path).parent if path != ":memory:" else Path("data")
    return base / "exports"


def export(analysis_id: int, fmt: str, db_path: str | None = None, with_images: bool = True,
           doc: ReportDocument | None = None) -> dict[str, Any]:
    """Write the report file next to the database (exports/), log it in report_exports, return its bytes."""
    if fmt not in MIME:
        raise ValueError(f"format must be one of {tuple(MIME)}")
    doc = doc or document(analysis_id, db_path, with_images)
    data = pdf_report.write(doc) if fmt == "pdf" else excel_report.write(doc)
    folder = exports_dir(db_path)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"indo_hcm_ch6_analysis_{analysis_id}_{stamp}.{fmt}"
    path.write_bytes(data)
    with connection(db_path) as conn:
        export_id = repository.log_export(conn, analysis_id, fmt, str(path))
    return {"export_id": export_id, "path": str(path), "file_name": path.name, "mime": MIME[fmt], "data": data}


def export_both(analysis_id: int, db_path: str | None = None, with_images: bool = True) -> dict[str, dict]:
    """PDF and Excel from one ReportDocument (one read of the stored record)."""
    doc = document(analysis_id, db_path, with_images)
    return {fmt: export(analysis_id, fmt, db_path, doc=doc) for fmt in ("pdf", "xlsx")}


def list_exports(analysis_id: int, db_path: str | None = None) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        return repository.list_exports(conn, analysis_id)
