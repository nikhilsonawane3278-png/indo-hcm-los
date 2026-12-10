"""Single access point for Chapter 3 reference data (ids R3-nn) and errata (E3-nn)."""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from indo_hcm.refdata import ch03_multilane as ch03
from indo_hcm.refdata.ch03_errata import by_id as _errata_by_id

REFDATA_VERSION = "ch03-1.0.0 (verified 2026-12-10)"


def _build() -> Mapping[str, object]:
    items: dict[str, object] = {}
    for group in (ch03.COEFFICIENTS, ch03.RULES, ch03.VALUE_SETS, ch03.MODELS, ch03.GRIDS, ch03.BAND_TABLES):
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
        raise KeyError(f"unknown Chapter 3 reference-data id {item_id!r}") from None


def all_items() -> Mapping[str, object]:
    return _ITEMS
