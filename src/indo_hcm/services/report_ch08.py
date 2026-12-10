"""Chapter 8 PDF / Excel reports from a stored unsignalized analysis; each export is logged.

Same rules as the Chapter 6 report service: built only from the SQLite record plus fixed text from
the Chapter 8 reference data, never from the screen.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from indo_hcm.reports import charts as report_charts
from indo_hcm.reports import excel_report, pdf_report
from indo_hcm.reports.model import ReportDocument
from indo_hcm.reports.model_ch08 import build
from indo_hcm.services import unsignalized as u
from indo_hcm.services.report_service import MIME, ReportError, exports_dir
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection

METHOD_NOTES = [
    "Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 8 only. No equation, coefficient, PCU value, critical "
    "gap or LOS threshold from any other manual or chapter is used.",
    "Where the manual is unclear, the interpretation setting used (S8-1 to S8-14) is printed on each step it "
    "affects. Manual printing errors and inconsistencies are listed by erratum id (E8-01 to E8-28) and never "
    "corrected silently.",
    "Chapter 8 gives LOS per movement (Table 8.9, v/c). No intersection-wide LOS is defined, so none is reported.",
    "This report is generated from the analysis as saved in the database, not from the screen.",
]


def figures(chart_data: dict[str, Any]) -> dict[str, Any]:
    return report_charts.figures_ch08(chart_data)


def _policy_rows(policy: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for s in u.setting_specs():
        v = policy.get(s["key"], s["default"])
        shown = ", ".join(v) if isinstance(v, list | tuple) else v
        rows.append({"id": s["setting_id"], "key": s["key"], "value": shown,
                     "label": s["labels"].get(v, "") if isinstance(v, str) else "",
                     "default": s["default"], "changed": v != s["default"], "description": s["description"]})
    return rows


def _chart_images(outputs: dict[str, Any], with_images: bool) -> tuple[list[dict[str, Any]], str]:
    data = u.chart_data(outputs)
    figs = figures(data)
    if not figs:
        return [], "No movement was computed, so there is nothing to chart."
    specs = [("Volume to capacity ratio by movement with Table 8.9 LOS bands", figs["vc"], data["vc_caption"]),
             ("Demand and capacity by movement", figs["capacity"], data["capacity_caption"])]
    if not with_images:
        return [], "Chart images were not requested for this report."
    try:
        return [{"title": t, "png": report_charts.to_png(f), "caption": c} for t, f, c in specs], ""
    except Exception as exc:  # kaleido + Chrome needed; the report still completes
        return [], (f"Chart images could not be produced on this computer ({type(exc).__name__}: {exc}). "
                    "The same values are in the results tables. Install the 'kaleido' package (and Chrome) "
                    "to include the charts.")


def context(analysis_id: int, db_path: str | None = None, with_images: bool = True) -> dict[str, Any]:
    with connection(db_path) as conn:
        rec = repository.get_analysis(conn, analysis_id)
        if rec is None or rec.facility != u.FACILITY:
            raise ReportError(f"Analysis #{analysis_id} is not a saved Chapter 8 analysis.")
        project = repository.get_project(conn, rec.project_id) if rec.project_id else None
    steps = [u.present_step({**s.__dict__, "inputs": s.inputs, "settings": s.settings,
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
        "errata": [u.erratum_text(e) for e in sorted(cited, key=lambda x: int(x.split("-")[1]))],
        "labels": {"classes": u.CLASS_LABELS, "config": u.CONFIG_LABELS, "base": u.base_conditions()},
        "method_notes": METHOD_NOTES, "charts": charts, "chart_note": note,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def document(analysis_id: int, db_path: str | None = None, with_images: bool = True) -> ReportDocument:
    return build(context(analysis_id, db_path, with_images))


def export(analysis_id: int, fmt: str, db_path: str | None = None, with_images: bool = True,
           doc: ReportDocument | None = None) -> dict[str, Any]:
    if fmt not in MIME:
        raise ValueError(f"format must be one of {tuple(MIME)}")
    doc = doc or document(analysis_id, db_path, with_images)
    data = pdf_report.write(doc) if fmt == "pdf" else excel_report.write(doc)
    folder = exports_dir(db_path)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"indo_hcm_ch8_analysis_{analysis_id}_{stamp}.{fmt}"
    path.write_bytes(data)
    with connection(db_path) as conn:
        export_id = repository.log_export(conn, analysis_id, fmt, str(path))
    return {"export_id": export_id, "path": str(path), "file_name": path.name, "mime": MIME[fmt], "data": data}


def export_both(analysis_id: int, db_path: str | None = None, with_images: bool = True) -> dict[str, dict]:
    doc = document(analysis_id, db_path, with_images)
    return {fmt: export(analysis_id, fmt, db_path, doc=doc) for fmt in ("pdf", "xlsx")}
