"""Chapter 9 reference data: values as printed, sources and errata."""

from __future__ import annotations

from indo_hcm.refdata import ch09_registry as reg
from indo_hcm.refdata.errata_base import CLASSES as ERRATA_CLASSES


def test_table_9_7_shy_distances():
    t = reg.get("R9-03")
    assert [t.value(r, "low") for r in t.rows] == [0.3, 0.1, 0.2, 0.4, 0.4, 0.3, 0.8, 0.6, 0.9]
    assert [t.value(r, "high") for r in t.rows] == [0.5, 0.2, 0.4, 0.6, 0.6, 0.5, 1.1, 0.8, 1.2]


def test_table_9_10_footpaths():
    uppers = {"R9-05a": [13, 19, 30, 47, 69], "R9-05b": [13, 19, 27, 36, 42], "R9-05c": [15, 26, 32, 68, 78],
              "R9-05d": [12, 20, 32, 54, 91], "R9-05e": [16, 23, 34, 47, 59]}
    for rid, up in uppers.items():
        t = reg.get(rid)
        assert [b.upper for b in t.bands] == [*up, None] and t.bands[-1].printed == "Variable"
    assert reg.get("R9-05a").bands[4].lower == 41  # D/E overlap 41-47 (E9-03)


def test_tables_9_11_to_9_14():
    assert [b.upper for b in reg.get("R9-06").bands] == [5, 10, 25, 45, 80, None]
    assert [b.upper for b in reg.get("R9-07a").bands] == [10, 22, 46, 55, 70, None]
    assert [b.lower for b in reg.get("R9-07b").bands] == [None, 24.2, 28.2, 31.2, 37.2, 42.6]
    assert [b.lower for b in reg.get("R9-07c").bands] == [None, 0.4, 0.5, 0.75, 1.5, 2.5]
    assert [b.upper for b in reg.get("R9-08a").bands] == [12, 17, 27, 38, 52, None]
    assert [b.lower for b in reg.get("R9-08b").bands] == [None, 30.91, 45.65, 51.08, 55.03, 56.78]
    assert [b.lower for b in reg.get("R9-08c").bands] == [None, 0.6, 1.2, 1.9, 3.3, 4.89]
    assert [b.lower for b in reg.get("R9-09").bands] == [None, 52, 70, 106, 124]


def test_table_9e5_weights():
    t = reg.get("R9-11")
    assert [t.value(a, "COMMERCIAL") for a in t.rows] == [3.48, 3.35, 3.22, 3.16, 2.32, 3.10, 3.17, 3.05, 2.74, 2.98]
    assert [t.value(a, "TERMINAL") for a in t.rows] == [2.67, 2.18, 2.06, 2.39, 1.79, 3.08, 2.26, 2.22, 1.70, 1.92]
    assert [t.value(a, "RESIDENTIAL") for a in t.rows] == [3.37, 2.91, 2.68, 2.69, 2.03, 2.73, 3.02, 2.66, 2.2,
                                                            2.09]
    assert [t.value(a, "INSTITUTIONAL") for a in t.rows][:3] == [3.59, 3.39, 3.07]
    assert [t.value(a, "RECREATIONAL") for a in t.rows][-3:] == [3.11, 3.22, 2.66]


def test_sources_and_errata():
    for item in reg.all_items().values():
        assert item.source.chapter == 9 and item.source.pdf_page == 344 + int(item.source.manual_page.split("-")[1])
    assert list(reg.ERRATA) == [f"E9-{n:02d}" for n in range(1, 11)]
    for e in reg.ERRATA.values():
        assert e.classification in ERRATA_CLASSES
        for a in e.affects:
            assert a.startswith("S9-") or a in reg.all_items()
