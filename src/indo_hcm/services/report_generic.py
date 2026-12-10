"""PDF / Excel reports for the chapters built after Chapter 8, from the stored record only; each export
is logged. File names: indo_hcm_ch{n}_analysis_{id}_{stamp}.{pdf|xlsx}."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from indo_hcm.reports import charts as report_charts
from indo_hcm.reports import excel_report, pdf_report
from indo_hcm.reports.model import ReportDocument
from indo_hcm.reports.model_generic import build
from indo_hcm.services import facilities as F
from indo_hcm.services.report_service import MIME, ReportError, exports_dir
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection


def figures(sp: F.FacilitySpec, outputs: dict[str, Any]) -> dict[str, Any]:
    return report_charts.figures_generic(F.chart_data(sp, outputs))


def _policy_rows(sp: F.FacilitySpec, policy: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for s in F.setting_specs(sp):
        v = policy.get(s["key"], s["default"])
        rows.append({"id": s["setting_id"], "key": s["key"], "value": v, "label": s["labels"].get(v, ""),
                     "default": s["default"], "changed": v != s["default"], "description": s["description"]})
    return rows


def _shown(f: F.FieldSpec, form: dict[str, Any]) -> bool:
    return all(form.get(k) in vals for k, vals in f.show_if.items())


def _charts(sp, outputs, with_images):
    series = F.chart_data(sp, outputs)
    if not series:
        return [], "No chart for this analysis."
    if not with_images:
        return [], "Chart images were not requested for this report."
    try:
        return [{"title": c["title"], "png": report_charts.to_png(report_charts.series_figure(c)),
                 "caption": c["caption"]} for c in series], ""
    except Exception as exc:  # kaleido + Chrome needed; the report still completes
        return [], (f"Chart images could not be produced on this computer ({type(exc).__name__}: {exc}). "
                    "The same values are in the results tables.")


def context(sp: F.FacilitySpec, analysis_id: int, db_path: str | None = None, with_images: bool = True):
    with connection(db_path) as conn:
        rec = repository.get_analysis(conn, analysis_id)
        if rec is None or rec.facility != sp.facility:
            raise ReportError(f"Analysis #{analysis_id} is not a saved {sp.title} analysis.")
        project = repository.get_project(conn, rec.project_id) if rec.project_id else None
    steps = [F.present_step(sp, {**s.__dict__, "inputs": s.inputs, "settings": s.settings,
                                 "refdata_ids": list(s.refdata_ids), "erratum_ids": list(s.erratum_ids)})
             for s in rec.steps]
    cited = set(rec.outputs.get("errata_cited", [])) | {e for s in rec.steps for e in s.erratum_ids} \
        | {e for w in rec.warnings for e in w.erratum_ids}
    charts, note = _charts(sp, rec.outputs, with_images)
    ids = sorted(cited, key=lambda x: int(x.split("-")[1]))
    sids = sorted(sp.policy_cls.SETTING_IDS.values(), key=lambda x: int(x.split("-")[1]))
    return {
        "analysis": {"id": rec.id, "title": rec.title, "created_at": rec.created_at, "status": rec.status,
                     "engine_version": rec.engine_version, "data_version": rec.data_version,
                     "parent_id": rec.parent_id},
        "project": project, "form": rec.inputs, "outputs": rec.outputs, "policy_rows": _policy_rows(sp, rec.policy),
        "steps": steps, "warnings": [w.__dict__ for w in rec.warnings if w.level != "info"],
        "errata": [F.erratum_text(sp, e) for e in ids], "facility_title": sp.title,
        "fields": [{"key": f.key, "label": f.label, "unit": f.unit, "shown": _shown(f, rec.inputs)}
                   for f in sp.fields],
        "policy_title": f"Interpretation settings {sids[0]} to {sids[-1]}" if sids else "Interpretation settings",
        "method_notes": list(sp.method_notes) + ["This report is generated from the analysis as saved in the "
                                                 "database, not from the screen."],
        "charts": charts, "chart_note": note,
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }


def document(sp, analysis_id, db_path=None, with_images=True) -> ReportDocument:
    return build(context(sp, analysis_id, db_path, with_images))


def export(sp, analysis_id: int, fmt: str, db_path: str | None = None, with_images: bool = True,
           doc: ReportDocument | None = None) -> dict[str, Any]:
    if fmt not in MIME:
        raise ValueError(f"format must be one of {tuple(MIME)}")
    doc = doc or document(sp, analysis_id, db_path, with_images)
    data = pdf_report.write(doc) if fmt == "pdf" else excel_report.write(doc)
    folder = exports_dir(db_path)
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    path = folder / f"indo_hcm_ch{sp.chapter}_analysis_{analysis_id}_{stamp}.{fmt}"
    path.write_bytes(data)
    with connection(db_path) as conn:
        export_id = repository.log_export(conn, analysis_id, fmt, str(path))
    return {"export_id": export_id, "path": str(path), "file_name": path.name, "mime": MIME[fmt], "data": data}


def export_both(sp, analysis_id: int, db_path: str | None = None, with_images: bool = True) -> dict[str, dict]:
    doc = document(sp, analysis_id, db_path, with_images)
    return {fmt: export(sp, analysis_id, fmt, db_path, doc=doc) for fmt in ("pdf", "xlsx")}
