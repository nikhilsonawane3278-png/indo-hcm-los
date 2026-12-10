"""PDF writer (ReportLab). Lays out a ReportDocument; adds nothing to its content."""

from __future__ import annotations

import io
import unicodedata
from typing import Any
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    LongTable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from indo_hcm.reports.model import ReportDocument, StepEntry
from indo_hcm.reports.model import Table as RTable

PAGE = landscape(A4)
MARGIN = 12 * mm
WIDTH = PAGE[0] - 2 * MARGIN
GRID = colors.HexColor("#cccccc")
HEAD_BG = colors.HexColor("#eeeeee")

_base = getSampleStyleSheet()
H1 = ParagraphStyle("h1", parent=_base["Title"], fontSize=16, leading=20, alignment=TA_LEFT)
H2 = ParagraphStyle("h2", parent=_base["Heading2"], fontSize=12.5, leading=15, spaceBefore=8, spaceAfter=4)
H3 = ParagraphStyle("h3", parent=_base["Heading3"], fontSize=10, leading=12, spaceBefore=6, spaceAfter=2)
BODY = ParagraphStyle("body", parent=_base["BodyText"], fontSize=8.5, leading=10.5)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=7.2, leading=8.6)
CELL_B = ParagraphStyle("cellb", parent=CELL, fontName="Helvetica-Bold")
MONO = ParagraphStyle("mono", parent=CELL, fontName="Courier", fontSize=7, leading=8.4)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=7, leading=8.5, textColor=colors.HexColor("#555555"))


def plain(text: Any) -> str:
    """Text the standard PDF fonts can show: characters outside cp1252 are decomposed or replaced."""
    s = str(text)
    out = []
    for ch in s:
        try:
            ch.encode("cp1252")
            out.append(ch)
        except UnicodeEncodeError:
            dec = unicodedata.normalize("NFKD", ch).encode("ascii", "ignore").decode()
            out.append(dec or "?")
    return "".join(out)


def fmt(v: Any) -> str:
    """Display formatting only (6 significant figures)."""
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return format(v, ".6g")
    if isinstance(v, list | tuple):
        return "(" + ", ".join(fmt(x) for x in v) + ")"
    return str(v)


def P(text: Any, style=CELL) -> Paragraph:
    return Paragraph(escape(plain(text)).replace("\n", "<br/>"), style)


def _style(header: bool = True) -> TableStyle:
    cmds = [("GRID", (0, 0), (-1, -1), 0.4, GRID), ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
            ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header:
        cmds.append(("BACKGROUND", (0, 0), (-1, 0), HEAD_BG))
    return TableStyle(cmds)


def table(t: RTable, widths: list[float] | None = None) -> list:
    data = [[P(c, CELL_B) for c in t.columns]] + [[P(fmt(v)) for v in row] for row in t.rows]
    if not t.rows:
        data.append([P("none")] + [P("") for _ in t.columns[1:]])
    if widths is None:
        widths = [WIDTH / len(t.columns)] * len(t.columns)
    flow = [Paragraph(escape(plain(t.title)), H3), LongTable(data, colWidths=widths, repeatRows=1, style=_style())]
    if t.note:
        flow.append(P(t.note, SMALL))
    return flow


def _weights(weights: list[float]) -> list[float]:
    total = sum(weights)
    return [WIDTH * w / total for w in weights]


def step_block(s: StepEntry) -> KeepTogether:
    label = f"Step {s.seq} · {s.step_id} · {s.title} · {s.scope}" + (" · final output" if s.is_final else "")
    inputs = "; ".join(f"{n} = {fmt(v)}{(' ' + u) if u and u != '-' else ''} [{o}]" for n, v, u, o in s.inputs) \
        or "-"
    unit = "" if s.unit in ("", "-") else f" {s.unit}"
    rows = [
        ["Equation", P(f"{s.reference}:  {s.formula}", MONO)],
        ["Inputs", P(inputs)],
        ["Substituted", P(s.substituted or "-", MONO)],
        ["Result", P(f"{fmt(s.result)}{unit}  ({'final output' if s.is_final else 'intermediate'})")],
        ["Source", P(f"{s.cite}  |  Chapter {s.chapter}, Section {s.section or '-'}, {s.item}, page {s.page}"
                     + (f"  |  Reference data: {', '.join(s.refdata_ids)}" if s.refdata_ids else ""))],
    ]
    if s.settings:
        rows.append(["Settings", P("; ".join(s.settings))])
    if s.errata_ids:
        rows.append(["Errata", P(", ".join(s.errata_ids) + " (explained in the errata section)")])
    if s.notes:
        rows.append(["Notes", P("\n".join(s.notes))])
    rows = [[P(r[0], CELL_B), r[1]] for r in rows]
    t = Table(rows, colWidths=_weights([1, 9]), style=_style(header=False))
    return KeepTogether([Paragraph(escape(plain(label)), H3), t])


def _footer(title: str):
    def draw(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.HexColor("#555555"))
        canvas.drawString(MARGIN, 7 * mm, plain(title)[:150])
        canvas.drawRightString(PAGE[0] - MARGIN, 7 * mm, f"Page {doc.page}")
        canvas.restoreState()
    return draw


def write(doc: ReportDocument) -> bytes:
    buf = io.BytesIO()
    pdf = SimpleDocTemplate(buf, pagesize=PAGE, leftMargin=MARGIN, rightMargin=MARGIN, topMargin=MARGIN,
                            bottomMargin=14 * mm, title=plain(doc.title), author="Indo-HCM LOS Calculator",
                            subject=plain(doc.subject))
    f: list = [Paragraph(escape(plain(doc.title)), H1), P(doc.subtitle, BODY), Spacer(0, 4)]
    f.append(Table([[P(k, CELL_B), P(v)] for k, v in doc.header], colWidths=_weights([1, 6]),
                   style=_style(header=False)))
    f += [Paragraph("Method", H3)] + [P(n, BODY) for n in doc.method_notes]

    f.append(Paragraph("1. Results and LOS", H2))
    for n, t in enumerate(doc.summary_tables):
        w = doc.summary_weights[n] if n < len(doc.summary_weights) else None
        f += table(t, _weights(list(w)) if w else None)

    f.append(Paragraph("2. Charts", H2))
    for c in doc.charts:
        if c.png:
            img = Image(io.BytesIO(c.png))
            ratio = img.imageHeight / img.imageWidth
            img.drawWidth, img.drawHeight = WIDTH * 0.8, WIDTH * 0.8 * ratio
            f.append(KeepTogether([Paragraph(escape(plain(c.title)), H3), img, P(c.caption, SMALL)]))
    if doc.chart_note:
        f.append(P(doc.chart_note, BODY))

    f += [PageBreak(), Paragraph("3. Inputs (as saved, with units)", H2)]
    for t in doc.input_tables:
        f += table(t)

    f.append(Paragraph("4. Interpretation settings", H2))
    f.append(P("Changes from the approved defaults: " + ("; ".join(doc.deviations) if doc.deviations else "none"),
               BODY))
    f += table(doc.policy_table, _weights([0.6, 1.3, 2.4, 1.3, 0.6, 5]))
    if doc.interpretations:
        f.append(Paragraph("Interpretations disclosed by the engine", H3))
        f.append(Table([[P(k, CELL_B), P(v)] for k, v in doc.interpretations], colWidths=_weights([1, 6]),
                       style=_style(header=False)))

    f.append(Paragraph("5. Validation warnings and manual errata", H2))
    f += table(doc.warnings_table, _weights([0.6, 0.8, 1, 4, 2.4, 0.8]))
    f += table(doc.errata_table, _weights([0.6, 2, 0.9, 1.6, 3.5, 3]))

    f += [PageBreak(), Paragraph(f"6. Step-by-step calculation ({len(doc.steps)} steps)", H2),
          P("Every step as stored: equation, inputs with origin, substitution, result, Indo-HCM 2017 source, "
            "interpretation settings and errata. Displayed to 6 significant figures.", BODY)]
    f += [step_block(s) for s in doc.steps]

    f += [PageBreak(), Paragraph("7. References", H2)]
    f += table(doc.references_table, _weights([6, 2]))
    pdf.build(f, onFirstPage=_footer(doc.title), onLaterPages=_footer(doc.title))
    return buf.getvalue()
