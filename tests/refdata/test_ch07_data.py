"""Chapter 7 reference data: values as printed (Table 7.4 checked against the page image), sources and errata."""

from __future__ import annotations

from indo_hcm.refdata import ch07_registry as reg
from indo_hcm.refdata.errata_base import CLASSES as ERRATA_CLASSES


def test_table_7_4():
    t = reg.get("R7-04")
    assert [t.value(d, "LCV") for d in t.rows] == [1.88, 1.65, 1.53, 1.46]
    assert [t.value(d, "HV") for d in t.rows] == [3.65, 3.45, 3.20, 3.05]
    assert [t.value(d, "CY") for d in t.rows] == [0.18, 0.21, 0.25, 0.28]
    assert [t.value(d, "CYR") for d in t.rows] == [1.12, 1.31, 1.56, 1.74]
    assert {t.value(d, c) for d in t.rows for c in ("TW", "AUTO", "SC", "BC", "ADV")} == {0.32, 0.83, 1.0, 1.4, 4.0}


def test_tables_7_5_and_7_6():
    t5, t6 = reg.get("R7-05"), reg.get("R7-06")
    assert [t5.value(d, "Tc") for d in t5.rows] == [2.0, 1.9, 1.65, 1.6]
    assert [t6.value(d, "A") for d in t6.rows] == [2384, 2571, 2903, 2975]
    for d in t6.rows:  # Table 7.6 A = 3600/Tf to the printed precision
        assert abs(3600 / t6.value(d, "Tf") - t6.value(d, "A")) < 2


def test_los_table():
    assert [b.upper for b in reg.get("R7-11").bands] == [5, 15, 20, 35, 65, None]


def test_sources_and_errata():
    for item in reg.all_items().values():
        assert item.source.chapter == 7 and item.source.pdf_page == 272 + int(item.source.manual_page.split("-")[1])
    assert list(reg.ERRATA) == [f"E7-{n:02d}" for n in range(1, 9)]
    for e in reg.ERRATA.values():
        assert e.classification in ERRATA_CLASSES
        for a in e.affects:
            assert a.startswith("S7-") or a in reg.all_items()
