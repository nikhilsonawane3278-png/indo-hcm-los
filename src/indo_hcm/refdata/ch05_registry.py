"""Single access point for Chapter 5 reference data (ids R5-nn) and errata (E5-nn)."""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from indo_hcm.refdata import ch05_urban_roads as ch05
from indo_hcm.refdata.ch05_errata import by_id as _errata_by_id

REFDATA_VERSION = "ch05-1.0.0 (verified 2026-12-10)"


def _build() -> Mapping[str, object]:
    items: dict[str, object] = {}
    for group in (ch05.COEFFICIENTS, ch05.RULES, ch05.VALUE_SETS, ch05.MODELS, ch05.GRIDS, ch05.BAND_TABLES):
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
        raise KeyError(f"unknown Chapter 5 reference-data id {item_id!r}") from None


def all_items() -> Mapping[str, object]:
    return _ITEMS
