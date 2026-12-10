"""Excel writer (OpenPyXL). Sheets: Summary, Inputs, Steps, Warnings & Errata, References.
Numbers are written unrounded, as stored (OpenPyXL keeps 16 significant digits; Excel shows 15)."""

from __future__ import annotations

import io
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from indo_hcm.reports.model import ReportDocument
from indo_hcm.reports.model import Table as RTable

SHEETS = ("Summary", "Inputs", "Steps", "Warnings & Errata", "References")
STEP_COLUMNS = ["Seq", "Step", "Title", "Scope", "Category", "Reference", "Equation (LaTeX/text)", "Inputs",
                "Substituted", "Result", "Unit", "Final output", "Document", "Chapter", "Section",
                "Table/Equation", "Page", "Full citation", "Reference data", "Settings", "Errata", "Notes"]
BOLD = Font(bold=True)
TITLE = Font(bold=True, size=13)
HEAD_FILL = PatternFill("solid", fgColor="EEEEEE")
WRAP = Alignment(wrap_text=True, vertical="top")


def cell(v: Any) -> Any:
    if v is None or v == "":
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, int | float | str):
        return v
    if isinstance(v, list | tuple):
        return "(" + ", ".join(str(x) for x in v) + ")"
    return str(v)


def put(ws, row: int, col: int, value: Any):
    """Write one cell. Text that starts with '=' stays text (never a formula)."""
    x = ws.cell(row, col, cell(value))
    if isinstance(x.value, str) and x.value.startswith("="):
        x.data_type = "s"
    return x


def _put_table(ws, row: int, t: RTable) -> int:
    put(ws, row, 1, t.title).font = BOLD
    row += 1
    for j, c in enumerate(t.columns, 1):
        x = put(ws, row, j, c)
        x.font, x.fill, x.alignment = BOLD, HEAD_FILL, WRAP
    for r in t.rows:
        row += 1
        for j, v in enumerate(r, 1):
            put(ws, row, j, v).alignment = WRAP
    if t.note:
        row += 1
        put(ws, row, 1, t.note).font = Font(italic=True, size=9)
    return row + 2


def _widths(ws, widths: dict[int, float] | None = None, default: float = 16) -> None:
    for j in range(1, ws.max_column + 1):
        ws.column_dimensions[get_column_letter(j)].width = (widths or {}).get(j, default)


def write(doc: ReportDocument) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    put(ws, 1, 1, doc.title).font = TITLE
    put(ws, 2, 1, doc.subtitle)
    row = 4
    for k, v in doc.header:
        put(ws, row, 1, k).font = BOLD
        put(ws, row, 2, v).alignment = WRAP
        row += 1
    row += 1
    for n in doc.method_notes:
        put(ws, row, 1, n).alignment = Alignment(wrap_text=False)
        row += 1
    row += 1
    for t in doc.summary_tables:
        row = _put_table(ws, row, t)
    put(ws, row, 1, "Changes from the approved interpretation settings").font = BOLD
    for d in doc.deviations or ["none"]:
        row += 1
        put(ws, row, 1, d)
    if doc.chart_note:
        put(ws, row + 2, 1, doc.chart_note)
    _widths(ws, {1: 34, 2: 22})

    ws = wb.create_sheet("Inputs")
    row = 1
    for t in doc.input_tables + [doc.policy_table]:
        row = _put_table(ws, row, t)
    if doc.interpretations:
        row = _put_table(ws, row, RTable("Interpretations disclosed by the engine", ["Item", "Interpretation"],
                                         [list(x) for x in doc.interpretations]))
    _widths(ws, {1: 26, 3: 26, 6: 60})

    ws = wb.create_sheet("Steps")
    for j, c in enumerate(STEP_COLUMNS, 1):
        x = put(ws, 1, j, c)
        x.font, x.fill, x.alignment = BOLD, HEAD_FILL, WRAP
    for i, s in enumerate(doc.steps, 2):
        inputs = "; ".join(f"{n} = {cell(v)} {u} [{o}]".replace("  ", " ") for n, v, u, o in s.inputs)
        values = [s.seq, s.step_id, s.title, s.scope, s.category, s.reference, s.formula, inputs, s.substituted,
                  cell(s.result), s.unit, s.is_final, s.document, s.chapter, s.section, s.item, s.page, s.cite,
                  ", ".join(s.refdata_ids), "; ".join(s.settings), ", ".join(s.errata_ids), "\n".join(s.notes)]
        for j, v in enumerate(values, 1):
            put(ws, i, j, v).alignment = WRAP
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(STEP_COLUMNS))}{len(doc.steps) + 1}"
    _widths(ws, {1: 6, 2: 6, 3: 28, 4: 14, 7: 40, 8: 50, 9: 50, 10: 14, 18: 50, 20: 30, 22: 40}, 12)

    ws = wb.create_sheet("Warnings & Errata")
    row = _put_table(ws, 1, doc.warnings_table)
    _put_table(ws, row, doc.errata_table)
    _widths(ws, {4: 60, 5: 60, 6: 60}, 18)

    ws = wb.create_sheet("References")
    row = _put_table(ws, 1, doc.references_table)
    for n in doc.method_notes:
        put(ws, row, 1, n)
        row += 1
    _widths(ws, {1: 80, 2: 30})

    wb.properties.title = doc.title
    wb.properties.creator = "Indo-HCM LOS Calculator"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
