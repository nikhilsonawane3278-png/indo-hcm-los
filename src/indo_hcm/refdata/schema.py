"""Typed containers for reference data transcribed from Indo-HCM 2017.

Design rules (approved Chapter 6 checklist):
* Values are stored exactly as printed (``printed`` text) and as numbers.
  The numeric value is always derived from the printed text, never typed twice.
* Where the manual does not say whether a band boundary is inclusive, the
  inclusivity is stored as ``None`` (unspecified). Resolving it is an
  interpretation setting in the engine (S6, S8), not a property of the data.
* Nothing in this module corrects the manual. Known problems live in
  ``errata.py`` and are cross-referenced by id.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from types import MappingProxyType
from typing import Mapping

from indo_hcm.core.sources import SourceRef


def num(printed: str) -> float:
    """Numeric value of a printed number, e.g. "1.6*" -> 1.6, "0.4" -> 0.4."""
    cleaned = printed.strip().rstrip("*").strip()
    return float(Decimal(cleaned))


@dataclass(frozen=True)
class Coefficient:
    id: str
    name: str
    printed: str
    unit: str
    source: SourceRef
    notes: str = ""
    errata: tuple[str, ...] = ()

    @property
    def value(self) -> float:
        return num(self.printed)


@dataclass(frozen=True)
class PCUEntry:
    vehicle_class: str  # key, matches VehicleClass.key
    label_as_printed: str
    pcu_printed: str  # e.g. "1.6*"
    sd_printed: str  # e.g. "0.16", "Base", "-**"
    footnote_marks: str = ""  # "*" when the 15% validity note applies

    @property
    def pcu(self) -> float:
        return num(self.pcu_printed)

    @property
    def sd(self) -> float | None:
        s = self.sd_printed.strip()
        if s in ("Base",) or s.startswith("-"):
            return None
        return num(s)


@dataclass(frozen=True)
class VehicleClass:
    key: str
    serial: int
    name_as_printed: str
    notation: str
    description_as_printed: str
    group: str  # "motorized" | "non-motorized"


@dataclass(frozen=True)
class LookupTable:
    id: str
    name: str
    source: SourceRef
    entries: tuple  # tuple of typed entries (VehicleClass, PCUEntry, ...)
    notes: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()

    def by_key(self) -> Mapping[str, object]:
        out = {}
        for e in self.entries:
            k = getattr(e, "key", None) or getattr(e, "vehicle_class")
            if k in out:
                raise ValueError(f"duplicate key {k!r} in {self.id}")
            out[k] = e
        return out


@dataclass(frozen=True)
class Band:
    """One row band of a table, with bounds as printed.

    ``lower_inclusive``/``upper_inclusive``: True/False when the manual prints
    a sign (<, >, <=, >=); None when it does not say.
    """

    label: str
    printed: str
    lower: float | None
    upper: float | None
    lower_inclusive: bool | None
    upper_inclusive: bool | None

    def __post_init__(self) -> None:
        if self.lower is not None and self.upper is not None and self.lower >= self.upper:
            raise ValueError(f"band {self.label}: lower >= upper")
        if self.lower is None and self.lower_inclusive is not None:
            raise ValueError(f"band {self.label}: open lower end cannot have inclusivity")
        if self.upper is None and self.upper_inclusive is not None:
            raise ValueError(f"band {self.label}: open upper end cannot have inclusivity")


@dataclass(frozen=True)
class BandTable:
    """Bands -> result (e.g. LOS letter), or bands x columns -> value (Table 6.5)."""

    id: str
    name: str
    unit_of_bands: str
    source: SourceRef
    bands: tuple[Band, ...]
    columns: tuple[str, ...] = ()  # empty for a single-result table
    cells: Mapping[tuple[str, str], str] = field(default_factory=dict)  # (band label, column) -> printed
    column_labels_as_printed: Mapping[str, str] = field(default_factory=dict)
    notes: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()

    def value(self, band_label: str, column: str) -> float:
        return num(self.cells[(band_label, column)])


@dataclass(frozen=True)
class Piece:
    lower: float | None
    upper: float | None
    lower_inclusive: bool | None
    upper_inclusive: bool | None
    intercept_printed: str
    slope_printed: str  # "0" for a constant piece
    printed: str

    @property
    def intercept(self) -> float:
        return num(self.intercept_printed)

    @property
    def slope(self) -> float:
        return num(self.slope_printed)


@dataclass(frozen=True)
class PiecewiseLinear:
    id: str
    name: str
    variable: str
    variable_unit: str
    result_unit: str
    source: SourceRef
    pieces: tuple[Piece, ...]
    notes: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()


@dataclass(frozen=True)
class Variable:
    symbol: str
    meaning_as_printed: str
    unit: str


@dataclass(frozen=True)
class EquationRecord:
    """Documentation record of a printed equation.

    The engine implements the equation; this record holds the printed form,
    the variable legend and the ids of the coefficients that appear in it, so
    each calculation step can show and cite exactly what the manual printed.
    """

    id: str  # e.g. "Eq 6.4"
    name: str
    printed_text: str  # transcription of the printed equation
    latex: str
    variables: tuple[Variable, ...]
    coefficient_ids: tuple[str, ...]
    source: SourceRef
    conditions: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()


@dataclass(frozen=True)
class Rule:
    id: str
    text_as_printed: str
    summary: str
    source: SourceRef
    errata: tuple[str, ...] = ()


@dataclass(frozen=True)
class MovementCombination:
    key: str
    serial: int
    operation_as_printed: str
    movement_groups: int
    groups: tuple[tuple[str, ...], ...]  # e.g. (("L", "T", "R"),)


# ---------------------------------------------------------------------------
# Structures added for Chapter 8 (unsignalized intersections). Chapter-neutral.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class MovementEntry:
    """One numbered movement of an intersection figure (e.g. Fig 8.8) with its priority rank.

    ``rank_printed`` is the rank as printed ("1".."4"), or "" when the manual gives none.
    ``analysis_row`` names the movement row used by the capacity tables, or None when the
    movement is not analysed.
    """

    key: str  # "M1".."M12"
    number: int
    road: str  # "major" | "minor"
    approach: str  # "A".."D", as labelled in this software (the figure has no approach letters)
    turn: str  # "RT" | "T" | "LT"
    rank_printed: str
    analysis_row: str | None
    in_three_leg: bool


@dataclass(frozen=True)
class PCUValue:
    """A PCU value as printed, optionally restricted to some movements (``applies_to_printed``)."""

    key: str
    vehicle_class: str
    label_as_printed: str
    pcu_printed: str
    applies_to_printed: str = ""

    @property
    def pcu(self) -> float:
        return num(self.pcu_printed)


@dataclass(frozen=True)
class FlowTerm:
    movement: int
    coefficient_printed: str  # "1" when printed without a coefficient

    @property
    def coefficient(self) -> float:
        return num(self.coefficient_printed)


@dataclass(frozen=True)
class LinearFlowEquation:
    """A printed linear combination of movement flows, e.g. Vc,1 = 1.5 v5 + v6 + v7."""

    id: str
    name: str
    equation_id: str  # e.g. "Eq 8.3"
    subject_movement: int
    configuration: str  # e.g. "FOUR_LANE_DIVIDED"
    printed: str
    terms: tuple[FlowTerm, ...]
    source: SourceRef
    notes: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        moves = [t.movement for t in self.terms]
        if len(set(moves)) != len(moves):
            raise ValueError(f"{self.id}: a movement appears twice")
        if self.subject_movement in moves:
            raise ValueError(f"{self.id}: subject movement cannot conflict with itself")


@dataclass(frozen=True)
class GridTable:
    """Rows x columns -> printed value. Cells printed as a dash are blank (no value given)."""

    id: str
    name: str
    unit: str
    source: SourceRef
    rows: tuple[str, ...]
    columns: tuple[str, ...]
    cells: Mapping[tuple[str, str], str]
    row_labels_as_printed: Mapping[str, str] = field(default_factory=dict)
    column_labels_as_printed: Mapping[str, str] = field(default_factory=dict)
    blank_marks: tuple[str, ...] = ("-",)
    notes: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        expected = {(r, c) for r in self.rows for c in self.columns}
        if set(self.cells) != expected:
            missing = sorted(expected - set(self.cells))
            extra = sorted(set(self.cells) - expected)
            raise ValueError(f"{self.id}: cells do not match rows x columns (missing {missing}, extra {extra})")
        object.__setattr__(self, "cells", MappingProxyType(dict(self.cells)))
        object.__setattr__(self, "row_labels_as_printed", MappingProxyType(dict(self.row_labels_as_printed)))
        object.__setattr__(self, "column_labels_as_printed", MappingProxyType(dict(self.column_labels_as_printed)))

    def printed(self, row: str, column: str) -> str:
        return self.cells[(row, column)]

    def is_blank(self, row: str, column: str) -> bool:
        return self.cells[(row, column)].strip() in self.blank_marks

    def value(self, row: str, column: str) -> float | None:
        """Numeric value, or None for a blank (dash) cell. Never substitutes another cell."""
        if self.is_blank(row, column):
            return None
        return num(self.cells[(row, column)])


# ---------------------------------------------------------------------------
# Structures added for the segment chapters (2-5) and later chapters. Chapter-neutral.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class RangeValue:
    """A value printed as a range plus a recommended single value (e.g. a PCU 'Range' and 'Median')."""

    key: str
    label_as_printed: str
    range_printed: str  # e.g. "1.4 - 1.5", "-" when no range is printed
    value_printed: str  # e.g. "1.45"

    @property
    def value(self) -> float:
        return num(self.value_printed)


@dataclass(frozen=True)
class ValueSet:
    """A set of printed values for one facility variant (e.g. Table 3.4 medians for six-lane roads)."""

    id: str
    name: str
    variant: str
    unit: str
    source: SourceRef
    entries: tuple[RangeValue, ...]
    notes: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        keys = [e.key for e in self.entries]
        if len(set(keys)) != len(keys):
            raise ValueError(f"{self.id}: duplicate key")

    def get(self, key: str) -> RangeValue | None:
        return next((e for e in self.entries if e.key == key), None)


@dataclass(frozen=True)
class LinearTerm:
    variable: str  # e.g. "p_BC", "1/N", "IRI"
    coefficient_printed: str  # signed, e.g. "-1.5"

    @property
    def coefficient(self) -> float:
        return num(self.coefficient_printed)


@dataclass(frozen=True)
class LinearModel:
    """A printed linear equation y = constant + sum(coefficient x variable), coefficients as printed."""

    id: str
    name: str
    equation_id: str
    variant: str
    printed: str
    result: str
    result_unit: str
    constant_printed: str
    terms: tuple[LinearTerm, ...]
    source: SourceRef
    notes: tuple[str, ...] = ()
    errata: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        names = [t.variable for t in self.terms]
        if len(set(names)) != len(names):
            raise ValueError(f"{self.id}: a variable appears twice")

    @property
    def constant(self) -> float:
        return num(self.constant_printed)

    def coefficient(self, variable: str) -> float:
        for t in self.terms:
            if t.variable == variable:
                return t.coefficient
        raise KeyError(f"{self.id} has no term in {variable}")

    def variables(self) -> tuple[str, ...]:
        return tuple(t.variable for t in self.terms)
