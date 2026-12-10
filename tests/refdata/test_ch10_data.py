"""Chapter 10 reference data: values as printed (checked against the page images), sources and errata."""

from __future__ import annotations

from indo_hcm.refdata import ch10_registry as reg
from indo_hcm.refdata.ch10_reliability import TABLES
from indo_hcm.refdata.errata_base import CLASSES as ERRATA_CLASSES


def _uppers(key, corridor, measure):
    return [b.upper for b in TABLES[(key, corridor, measure)].bands]


def test_table_10_1_and_10_2():
    assert _uppers("private_tt", "UNINTERRUPTED", "avg") == [64, 80, 95, 136, None]
    assert _uppers("private_tt", "INTERRUPTED", "avg") == [75, 135, 186, 279, None]
    assert _uppers("private_tt", "INTERURBAN", "avg") == [40, 46, 50, 65, None]
    assert _uppers("private_ttr", "UNINTERRUPTED", "pt") == [73, 132, 209, 325, None]
    assert _uppers("private_ttr", "INTERRUPTED", "bt") == [10, 38, 69, 174, None]
    assert _uppers("private_ttr", "INTERURBAN", "bt") == [5, 14, 31, 73, None]
    assert TABLES[("private_ttr", "INTERRUPTED", "pt")].bands[0].upper_inclusive is False  # '< 87'


def test_table_10_3():
    assert _uppers("private_ttr", "INTERRUPTED", "pti") == [1.6, 3.0, 4.5, 5.8, None]
    assert TABLES[("private_ttr", "INTERRUPTED", "pti")].bands[0].upper_inclusive is True  # underlined '<' = '≤'
    assert [b.lower for b in TABLES[("private_ttr", "INTERRUPTED", "bti")].bands] == [None, 0.1, 0.31, 0.7, 1.3]
    assert _uppers("private_ttr", "INTERURBAN", "bti") == [0.05, 0.3, 0.6, 1.3, None]


def test_tables_10_4_to_10_7():
    assert _uppers("brts", "", "spread") == [0.8, 1.5, 2.3, 3.1, None]
    assert _uppers("bus", "", "bti") == [15, 28, 30, 38, None] and TABLES[("bus", "", "bti")].unit_of_bands == "%"
    assert [b.lower for b in TABLES[("two_wheeler", "", "pt")].bands] == [None, 0.6, 1.5, 1.8, 3.45]  # gap (E10-05)
    assert _uppers("two_wheeler", "", "pti") == [1.65, 2.1, 2.78, 3.55, None]
    assert _uppers("car_4lane", "", "pti") == [1.1, 1.4, 1.6, 1.8, None]
    assert len(TABLES) == 3 + 12 + 3 + 6 + 6 + 5


def test_sources_and_errata():
    for item in reg.all_items().values():
        assert item.source.chapter == 10 and item.source.pdf_page == 387 + int(item.source.manual_page.split("-")[1])
    assert list(reg.ERRATA) == [f"E10-{n:02d}" for n in range(1, 11)]
    for e in reg.ERRATA.values():
        assert e.classification in ERRATA_CLASSES
        for a in e.affects:
            assert a.startswith("S10-") or a in reg.all_items()
    for t in TABLES.values():
        assert all(e in reg.ERRATA for e in t.errata)
