"""Single access point for Chapter 4 reference data (ids R4-nn) and errata (E4-nn)."""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from indo_hcm.refdata import ch04_expressways as ch04
from indo_hcm.refdata.ch04_errata import by_id as _errata_by_id

REFDATA_VERSION = "ch04-1.0.0 (verified 2026-12-10)"


def _build() -> Mapping[str, object]:
    items: dict[str, object] = {}
    for group in (ch04.COEFFICIENTS, ch04.RULES, ch04.VALUE_SETS, ch04.MODELS, ch04.GRIDS, ch04.BAND_TABLES):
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
        raise KeyError(f"unknown Chapter 4 reference-data id {item_id!r}") from None


def all_items() -> Mapping[str, object]:
    return _ITEMS
