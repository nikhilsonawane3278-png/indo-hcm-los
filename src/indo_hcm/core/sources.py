"""Source references into the Indo-HCM 2017 manual.

Every number, table and equation the software uses carries a SourceRef, so a
result can always be traced back to the chapter, section, item and page of the
manual it came from.

Page numbering: the manual prints pages as "<chapter>-<n>" (e.g. "6-7").
``pdf_page`` is the page index in the distributed PDF
(410431558-Indo-HCM-2017-pdf.pdf); for Chapter 6, PDF page = 219 + n;
for Chapter 8, PDF page = 309 + n.
"""

from __future__ import annotations

from dataclasses import dataclass

MANUAL = "Indo-HCM 2017 (CSIR-CRRI)"


@dataclass(frozen=True)
class SourceRef:
    chapter: int
    item: str  # e.g. "Table 6.3", "Equation 6.4", "Section 6.6.1"
    manual_page: str  # as printed, e.g. "6-7"
    pdf_page: int
    section: str | None = None  # e.g. "6.5.3.1"
    note: str | None = None
    document: str = MANUAL

    def __post_init__(self) -> None:
        if not self.item:
            raise ValueError("SourceRef.item must not be empty")
        chap, _, num = self.manual_page.partition("-")
        front_matter = self.manual_page and set(self.manual_page) <= set("ivxlc")  # Executive Summary pages
        if not front_matter and (chap != str(self.chapter) or not num.isdigit()):
            raise ValueError(
                f"manual_page {self.manual_page!r} does not match chapter {self.chapter}"
            )
        if self.pdf_page < 1:
            raise ValueError("pdf_page must be >= 1")

    def cite(self) -> str:
        parts = [self.document, f"Ch. {self.chapter}"]
        if self.section:
            parts.append(f"Sec. {self.section}")
        parts.append(self.item)
        parts.append(f"p. {self.manual_page}")
        return ", ".join(parts)


def ch6(item: str, page: int, section: str | None = None, note: str | None = None) -> SourceRef:
    """Shorthand for a Chapter 6 reference; ``page`` is the printed page number n in "6-n"."""
    return SourceRef(
        chapter=6,
        item=item,
        manual_page=f"6-{page}",
        pdf_page=219 + page,
        section=section,
        note=note,
    )


def ch8(item: str, page: int, section: str | None = None, note: str | None = None) -> SourceRef:
    """Shorthand for a Chapter 8 reference; ``page`` is the printed page number n in "8-n"."""
    return SourceRef(
        chapter=8,
        item=item,
        manual_page=f"8-{page}",
        pdf_page=309 + page,
        section=section,
        note=note,
    )


# PDF page of printed page "n-1" minus one, per chapter (checked against the page footers).
PDF_OFFSETS = {2: 49, 3: 87, 4: 129, 5: 173, 6: 219, 7: 272, 8: 309, 9: 344, 10: 387}


def ref(chapter: int, item: str, page: int, section: str | None = None, note: str | None = None) -> SourceRef:
    """Reference to printed page "chapter-page" of any chapter (Chapters 2-5, 7, 9, 10 use this)."""
    return SourceRef(chapter=chapter, item=item, manual_page=f"{chapter}-{page}",
                     pdf_page=PDF_OFFSETS[chapter] + page, section=section, note=note)
