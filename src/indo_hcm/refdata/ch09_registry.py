"""Single access point for Chapter 9 reference data (ids R9-nn) and errata (E9-nn)."""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from indo_hcm.refdata import ch09_pedestrian as ch09
from indo_hcm.refdata.ch09_errata import by_id as _errata_by_id

REFDATA_VERSION = "ch09-1.0.0 (verified 2026-12-10)"


def _build() -> Mapping[str, object]:
    items: dict[str, object] = {}
    for group in (ch09.COEFFICIENTS, ch09.RULES, ch09.VALUE_SETS, ch09.MODELS, ch09.GRIDS, ch09.BAND_TABLES):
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
        raise KeyError(f"unknown Chapter 9 reference-data id {item_id!r}") from None


def all_items() -> Mapping[str, object]:
    return _ITEMS
