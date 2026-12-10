"""Single access point for Chapter 8 reference data, keyed by id (e.g. "R8-17", "Eq 8.13").

Kept separate from the Chapter 6 registry (``registry.py``) so that the two
chapters cannot read each other's values: the Chapter 8 engine imports only
this module, and this module imports only Chapter 8 data.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from indo_hcm.refdata import ch08_unsignalized as ch08
from indo_hcm.refdata.ch08_errata import by_id as _errata_by_id

REFDATA_VERSION = "ch08-1.0.0 (verified 2026-12-10)"


def _build() -> Mapping[str, object]:
    items: dict[str, object] = {}
    groups = (ch08.COEFFICIENTS, ch08.TABLES, ch08.GRID_TABLES, ch08.BAND_TABLES, ch08.RULES,
              ch08.FLOW_EQUATIONS, ch08.EQUATIONS)
    for group in groups:
        for item in group:
            if item.id in items:
                raise ValueError(f"duplicate reference-data id {item.id}")
            items[item.id] = item
    return MappingProxyType(items)


_ITEMS = _build()
ERRATA = MappingProxyType(_errata_by_id())


def get(item_id: str):
    try:
        return _ITEMS[item_id]
    except KeyError:
        raise KeyError(f"unknown Chapter 8 reference-data id {item_id!r}") from None


def all_items() -> Mapping[str, object]:
    return _ITEMS


def erratum(erratum_id: str):
    return ERRATA[erratum_id]


def flow_equations():
    """Eq 8.1-8.12 as structured records (R8-05..R8-16)."""
    return ch08.FLOW_EQUATIONS
