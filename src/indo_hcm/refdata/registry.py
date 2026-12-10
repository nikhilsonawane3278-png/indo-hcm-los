"""Single access point for reference data, keyed by id (e.g. "R6-02", "Eq 6.4").

Calculation code obtains every manual value through ``get`` so that each value
used can be reported with its id and source.
"""

from __future__ import annotations

from types import MappingProxyType
from typing import Mapping

from indo_hcm.refdata import ch06_signalized as ch06
from indo_hcm.refdata.errata import by_id as _errata_by_id

REFDATA_VERSION = "ch06-1.0.0 (verified 2026-12-10)"


def _build() -> Mapping[str, object]:
    items: dict[str, object] = {}
    groups = (ch06.COEFFICIENTS, ch06.TABLES, ch06.BAND_TABLES, ch06.PIECEWISE, ch06.RULES, ch06.EQUATIONS)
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
        raise KeyError(f"unknown reference-data id {item_id!r}") from None


def all_items() -> Mapping[str, object]:
    return _ITEMS


def erratum(erratum_id: str):
    return ERRATA[erratum_id]
