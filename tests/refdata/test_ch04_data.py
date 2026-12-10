"""Chapter 4 reference data: values as printed (checked against the page images), sources and errata."""

from __future__ import annotations

import pytest

from indo_hcm.refdata import ch04_registry as reg
from indo_hcm.refdata.errata_base import CLASSES as ERRATA_CLASSES
from indo_hcm.refdata.schema import BandTable, LinearModel

T44 = {"SC": (1.0, 1.0), "BC": (1.5, 1.5), "LCV": (3.2, 3.2), "BUS": (5.0, 5.0), "TAT": (5.2, 5.2), "MAT": (5.5, 5.6),
       "TW": (None, 0.4), "AUTO": (None, 1.0)}


@pytest.mark.parametrize("cls", sorted(T44))
def test_table_4_4_medians(cls):
    inter, urban = T44[cls]
    vs = reg.get("R4-08a")
    if inter is None:
        assert cls not in {e.key for e in vs.entries}
    else:
        assert vs.get(cls).value == inter
    assert reg.get("R4-08b").get(cls).value == urban


@pytest.mark.parametrize("rid,coefs", [
    ("R4-10", {"p_BC": 0.42, "p_LCV": 1.91, "p_BUS": 4.45, "p_TAT": 4.95, "p_MAT": 5.62, "1/n": -84}),
    ("R4-11", {"p_BC": 0.56, "p_LCV": 1.43, "p_BUS": 5.17, "p_TAT": 3.32, "p_MAT": 3.95, "1/n": 50.65}),
    ("R4-12", {"p_BC": 0.89, "p_LCV": 1.38, "p_BUS": 3.72, "p_TAT": 3.58, "p_MAT": 3.68, "1/n": 12.89}),
    ("R4-13", {"p_TW": 0.86, "p_AUTO": -0.67, "p_BC": 0.30, "p_LCV": 0.80, "p_BUS": 4.65, "p_TAT": 3.25,
               "p_MAT": 3.75, "1/n": 37.15}),
])
def test_se_equations(rid, coefs):
    m = reg.get(rid)
    assert isinstance(m, LinearModel) and m.constant == 1
    assert {v: m.coefficient(v) for v in m.variables()} == coefs


def test_capacities():
    assert [reg.get(r).value for r in ("R4-03a", "R4-03b", "R4-03c", "R4-04a", "R4-04b")] == [5000, 7500, 9200, 2500,
                                                                                              2300]
    assert [reg.get(r).value for r in ("R4-06a", "R4-06b", "R4-07a", "R4-07b")] == [30, 3, 7370, 5245]
    assert [reg.get(r).value for r in ("R4-09a", "R4-09b", "R4-09c")] == [0.3, 0.7, 0.9]


@pytest.mark.parametrize("rid,uppers", [
    ("R4-14", [15, 30, 50, 75, 95, None]), ("R4-16", [22, 47, 78, 126, 154, None]),
    ("R4-18", [30, 62, 103, 167, 204, None]), ("R4-15", [0.25, 0.5, 0.7, 0.93, 1.0, None]),
    ("R4-17", [0.25, 0.5, 0.75, 0.93, 1.0, None]), ("R4-19", [0.25, 0.5, 0.75, 0.93, 1.0, None])])
def test_los_tables(rid, uppers):
    t = reg.get(rid)
    assert isinstance(t, BandTable) and [b.label for b in t.bands] == list("ABCDEF")
    assert [b.upper for b in t.bands] == uppers
    assert "E4-02" in t.errata  # F row is from Annexure 4F, not printed


def test_sources_point_to_chapter_4_pages():
    for item in reg.all_items().values():
        src = item.source
        assert src.chapter == 4 and src.pdf_page == 129 + int(src.manual_page.split("-")[1])


def test_errata_register():
    assert list(reg.ERRATA) == [f"E4-{n:02d}" for n in range(1, 15)]
    for e in reg.ERRATA.values():
        assert e.classification in ERRATA_CLASSES and all(loc.chapter == 4 for loc in e.locations)
        for a in e.affects:
            assert a.startswith("S4-") or a in reg.all_items()
    for item in reg.all_items().values():
        for e in getattr(item, "errata", ()):
            assert e in reg.ERRATA
