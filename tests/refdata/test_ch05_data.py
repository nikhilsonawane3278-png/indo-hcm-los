"""Chapter 5 reference data: values as printed (checked against the page images), sources and errata."""

from __future__ import annotations

import pytest

from indo_hcm.refdata import ch05_registry as reg
from indo_hcm.refdata.errata_base import CLASSES as ERRATA_CLASSES
from indo_hcm.refdata.schema import BandTable, LinearModel

T53_MEDIANS = {  # Table 5.3 (p. 5-6), None = '-'
    "R5-04a": dict(TW=0.20, AUTO=0.73, CAR=1.00, BUS=3.77, MB=1.80, LCV=2.30, TAT=3.70, MAT=None, TT=4.50, CYCLE=0.39,
                   CYR=None),
    "R5-04b": dict(TW=0.20, AUTO=0.80, CAR=1.00, BUS=4.58, MB=2.10, LCV=2.30, TAT=3.80, MAT=5.10, TT=5.38, CYCLE=0.39,
                   CYR=2.04),
    "R5-04c": dict(TW=0.21, AUTO=0.83, CAR=1.00, BUS=4.60, MB=2.16, LCV=2.30, TAT=3.90, MAT=5.90, TT=5.47, CYCLE=0.46,
                   CYR=2.04),
    "R5-04d": dict(TW=0.24, AUTO=0.96, CAR=1.00, BUS=4.60, MB=2.16, LCV=2.38, TAT=3.90, MAT=5.90, TT=5.88, CYCLE=None,
                   CYR=None),
    "R5-04e": dict(TW=0.24, AUTO=0.96, CAR=1.00, BUS=4.60, MB=2.61, LCV=2.38, TAT=3.90, MAT=5.90, TT=None, CYCLE=None,
                   CYR=None),
}
T52 = {"R5-03a": dict(TW=0.20, AUTO=0.73, CAR=1.00, BUS=3.77, MB=1.80, LCV=2.30, TAT=3.70, MAT=None, TT=4.50,
                      CYCLE=0.39, CYR=1.80),
       "R5-03b": dict(TW=0.22, AUTO=0.90, CAR=1.00, BUS=4.60, MB=2.07, LCV=2.38, TAT=3.90, MAT=5.90, TT=5.40,
                      CYCLE=0.42, CYR=2.04)}


@pytest.mark.parametrize("rid,expected", [*T53_MEDIANS.items(), *T52.items()])
def test_pcu_medians(rid, expected):
    vs = reg.get(rid)
    got = {k: (vs.get(k).value if vs.get(k) else None) for k in expected}
    assert got == expected


@pytest.mark.parametrize("rid,coefs", [
    ("R5-05", {"p_TW": -0.77, "p_AUTO": -0.28, "p_LCV": 0.53, "p_BUS": 2.60, "p_HV": 1.83, "p_NMT": -0.66,
               "1/N": 12.71}),
    ("R5-06", {"p_TW": -0.85, "p_AUTO": -0.31, "p_LCV": 0.60, "p_BUS": 3.09, "p_HV": 1.06, "p_NMT": -1.30,
               "1/N": -1.29})])
def test_se_equations(rid, coefs):
    m = reg.get(rid)
    assert isinstance(m, LinearModel) and m.constant == 1
    assert {v: m.coefficient(v) for v in m.variables()} == coefs


def test_table_5_4():
    assert [reg.get(f"R5-08{c}").value for c in "abcde"] == [2400, 2700, 4200, 6800, 10000]
    assert [reg.get(f"R5-09{c}").value for c in "abcde"] == [1200, 1350, 1400, 1700, 2000]
    assert [reg.get(f"R5-10{c}").value for c in "abcde"] == [1680, 1890, 2940, 4760, 7000]


@pytest.mark.parametrize("rid,uppers", [("R5-14", [0.35, 0.55, 0.70, 0.85, 1.00, None]),
                                        ("R5-15", [0.15, 0.45, 0.75, 0.85, 1.00, None]),
                                        ("R5-16", [6, 11, 20, 54, 88, None]), ("R5-17", [22, 40, 58, 75, 83, None])])
def test_los_tables(rid, uppers):
    t = reg.get(rid)
    assert isinstance(t, BandTable) and [b.upper for b in t.bands] == uppers


@pytest.mark.parametrize("rid,factors", [("R5-19", [0.70, 0.65, 0.40]), ("R5-20", [0.65, 0.40]),
                                         ("R5-21", [0.80, 0.60]), ("R5-22", [0.90, 0.80]),
                                         ("R5-23", [0.90, 0.80, 0.70])])
def test_factor_tables(rid, factors):
    t = reg.get(rid)
    assert [t.value(b.label, "factor") for b in t.bands] == factors


def test_sources_point_to_chapter_5_pages():
    for item in reg.all_items().values():
        src = item.source
        assert src.chapter == 5 and src.pdf_page == 173 + int(src.manual_page.split("-")[1])


def test_errata_register():
    assert list(reg.ERRATA) == [f"E5-{n:02d}" for n in range(1, 14)]
    for e in reg.ERRATA.values():
        assert e.classification in ERRATA_CLASSES and all(loc.chapter == 5 for loc in e.locations)
        for a in e.affects:
            assert a.startswith("S5-") or a in reg.all_items()
    for item in reg.all_items().values():
        for e in getattr(item, "errata", ()):
            assert e in reg.ERRATA
