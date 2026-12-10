"""Shared structure of the errata registers (no chapter data here).

Each chapter keeps its own register module (``errata.py`` for Chapter 6,
``ch08_errata.py`` for Chapter 8). Only the record type and the list of
classifications are shared.

Classes:
  printing        - typographical/numbering error with no effect on a correct calculation
  inconsistency   - the manual uses different values or conventions in different places
  definition      - a symbol's printed definition conflicts with how the method must work
  conflict        - two places in the manual state different rules
  ambiguity       - the manual does not say enough to decide (needs an interpretation setting)
  omission        - something the method needs is not given in the manual
"""

from __future__ import annotations

from dataclasses import dataclass

from indo_hcm.core.sources import SourceRef

CLASSES = ("printing", "inconsistency", "definition", "conflict", "ambiguity", "omission")


@dataclass(frozen=True)
class Erratum:
    id: str
    title: str
    description: str
    locations: tuple[SourceRef, ...]
    classification: str
    software_handling: str
    affects: tuple[str, ...] = ()  # refdata ids, equation ids, setting ids
    found_in: str = "checklist"  # "checklist" (pre-check), "step-A recheck", "step-D validation"

    def __post_init__(self) -> None:
        if self.classification not in CLASSES:
            raise ValueError(f"{self.id}: unknown classification {self.classification!r}")
        if not self.locations:
            raise ValueError(f"{self.id}: at least one location is required")
