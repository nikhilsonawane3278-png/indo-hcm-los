"""Chapter 2 reference data: values as printed (checked against the page images), sources and errata."""

from __future__ import annotations

import pytest

from indo_hcm.refdata import ch02_registry as reg
from indo_hcm.refdata.errata_base import CLASSES as ERRATA_CLASSES


def test_table_2_4_and_2_5_samples():
    t = reg.get("R2-03")
    assert t.value("BC", "TL_low") == 1.13 and t.value("MAT", "TL_high") == 11.6 and t.value("ADV", "TL_median") == 11.5
    assert t.value("CY", "SL_low") is None
    c = reg.get("R2-04")
    assert (c.value("TW", "TL_a"), c.value("TW", "TL_b"), c.value("TW", "SL_a")) == (17, 64, 28)


@pytest.mark.parametrize("rid,coefs", [
    ("R2-06", {"p_BC": 0.01, "p_TW": -0.38, "p_AUTO": -0.29, "p_LCV": 0.231, "p_BUS": 1.18, "p_TAT": 0.77,
               "p_TT": 2.26, "1/N": -7.72}),
    ("R2-07", {"p_BC": 0.15, "p_TW": -0.702, "p_AUTO": 0.204, "p_LCV": 1.77, "p_BUS": 5.075, "p_TAT": 3.55,
               "p_TT": 4.598, "p_MAT": 5.414, "1/N": -1.239})])
def test_se(rid, coefs):
    m = reg.get(rid)
    assert m.constant == 1 and {v: m.coefficient(v) for v in m.variables()} == coefs


def test_capacity_models():
    assert [(reg.get(r).constant, reg.get(r).terms[0].coefficient) for r in ("R2-09", "R2-10", "R2-11", "R2-13",
                                                                              "R2-17", "R2-18", "R2-19", "R2-20")] == [
        (394, 34), (830, 16.4), (187, 12.4), (167, 23.6), (5082, -275), (3677, -203), (2956, -199), (945, -25)]


def test_factor_tables():
    assert [reg.get("R2-21").value("factor", c) for c in reg.get("R2-21").columns] == [0.86, 0.95, 1.0, 1.05, 1.14]
    assert [reg.get("R2-24").value("factor", c) for c in reg.get("R2-24").columns] == [1.0, 1.11, 1.17, 1.22, 1.33,
                                                                                       1.44]
    assert [reg.get("R2-25").value("factor", c) for c in reg.get("R2-25").columns] == [1.0, 0.967, 0.935, 0.902,
                                                                                       0.869, 0.836]


@pytest.mark.parametrize("rid,uppers", [("R2-29", [0.15, 0.25, 0.40, 0.55, 0.70, None]),
                                        ("R2-30", [0.25, 0.45, 0.60, 0.75, 1.0, None]),
                                        ("R2-33", [0.15, 0.30, 0.50, 0.80, 1.00, None])])
def test_los_tables(rid, uppers):
    assert [b.upper for b in reg.get(rid).bands] == uppers


def test_sources_point_to_chapter_2_pages():
    for item in reg.all_items().values():
        src = item.source
        assert src.chapter == 2
        if src.manual_page != "xi":
            assert src.pdf_page == 49 + int(src.manual_page.split("-")[1])


def test_errata_register():
    assert list(reg.ERRATA) == [f"E2-{n:02d}" for n in range(1, 15)]
    for e in reg.ERRATA.values():
        assert e.classification in ERRATA_CLASSES and all(loc.chapter == 2 for loc in e.locations)
        for a in e.affects:
            assert a.startswith("S2-") or a in reg.all_items()
