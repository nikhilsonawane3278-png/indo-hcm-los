"""Chapter 3 reference data: values as printed (checked against the page images), sources and errata."""

from __future__ import annotations

import pytest

from indo_hcm.refdata import ch03_registry as reg
from indo_hcm.refdata.ch03_multilane import CLASSES, FOUR, SIX
from indo_hcm.refdata.errata_base import CLASSES as ERRATA_CLASSES
from indo_hcm.refdata.schema import BandTable, LinearModel

T34 = {"SC": (1.00, 1.00), "BC": (1.45, 1.50), "TW": (0.40, 0.35), "AUTO": (1.20, 1.40), "LCV": (3.10, 3.40),
       "TAT": (4.40, 5.00), "MAT": (6.60, 8.60), "BUS": (5.00, 5.10), "TT": (6.20, 6.30)}


@pytest.mark.parametrize("cls", CLASSES)
def test_table_3_4_medians(cls):
    assert reg.get("R3-03a").get(cls).value == T34[cls][0]
    assert reg.get("R3-03b").get(cls).value == T34[cls][1]


@pytest.mark.parametrize("rid,coefs", [
    ("R3-05", {"p_BC": 0.6, "p_TW": -1.5, "p_LCV": 2.6, "p_TAT": 3.6, "p_MAT": 6.4, "p_AUTO": 1.2, "p_BUS": 4.8,
               "1/N": 59.8}),
    ("R3-06", {"p_BC": 0.7, "p_TW": -2.1, "p_LCV": 3.3, "p_TAT": 4.8, "p_MAT": 7.5, "p_AUTO": 1.2, "p_BUS": 5.0,
               "1/N": 64.7}),
])
def test_se_equations(rid, coefs):
    m = reg.get(rid)
    assert m.constant == 1 and {v: m.coefficient(v) for v in m.variables()} == coefs
    assert "p_TT" not in m.variables()


@pytest.mark.parametrize("vos", ["70", "80", "90", "100"])
@pytest.mark.parametrize("variant,rid", [(FOUR, "R3-08"), (SIX, "R3-09")])
def test_table_3_6_equals_equations(vos, variant, rid):
    m = reg.get(rid)
    assert m.constant + m.coefficient("VOS") * float(vos) == reg.get("R3-11").value(vos, variant)


def test_adjustment_equations():
    assert [reg.get("R3-12").coefficient(v) for v in ("IRI", "GR", "CU")] == [-4.7, -0.6, -0.03]
    assert [reg.get("R3-13").coefficient(v) for v in ("IRI", "GR", "CU")] == [-1.2, -0.4, -0.06]
    assert (reg.get("R3-15").constant, reg.get("R3-15").coefficient("PSW"), reg.get("R3-15").coefficient("UPSW")) \
        == (74, 188, 170)
    assert reg.get("R3-16").constant == 0 and reg.get("R3-16").coefficient("PSW") == 188
    assert (reg.get("R3-17").coefficient("PSW"), reg.get("R3-17").coefficient("UPSW")) == (153, 64)
    assert (reg.get("R3-14").value, reg.get("R3-18").value, reg.get("R3-19").value) == (2.7, 1.5, 2.5)
    assert (reg.get("R3-10a").value, reg.get("R3-10b").value, reg.get("R3-07a").value) == (70, 100, 2)


@pytest.mark.parametrize("rid,uppers", [("R3-20", [18, 27, 45, 64, 90, None]), ("R3-22", [27, 41, 68, 95, 136, None]),
                                        ("R3-21", [0.2, 0.3, 0.5, 0.7, 1.0, None]),
                                        ("R3-23", [0.2, 0.3, 0.5, 0.7, 1.0, None])])
def test_los_tables(rid, uppers):
    t = reg.get(rid)
    assert isinstance(t, BandTable) and [b.label for b in t.bands] == list("ABCDEF")
    assert [b.upper for b in t.bands] == uppers


def test_table_3_5_cells():
    t = reg.get("R3-04")
    assert t.value("SC", "FOUR_a") == 8 and t.value("MAT", "SIX_b") == 27 and t.value("TT", "FOUR_b") == 3


def test_sources_point_to_chapter_3_pages():
    for item in reg.all_items().values():
        src = item.source
        assert src.chapter == 3 and src.pdf_page == 87 + int(src.manual_page.split("-")[1])
    assert reg.get("R3-05").source.manual_page == "3-13" and reg.get("R3-20").source.manual_page == "3-17"


def test_errata_register():
    ids = list(reg.ERRATA)
    assert ids == [f"E3-{n:02d}" for n in range(1, 16)]
    for e in reg.ERRATA.values():
        assert e.classification in ERRATA_CLASSES and all(loc.chapter == 3 for loc in e.locations)
        for a in e.affects:
            assert a.startswith("S3-") or a in reg.all_items()
    for item in reg.all_items().values():
        for e in getattr(item, "errata", ()):
            assert e in reg.ERRATA


def test_models_are_linear_models():
    for rid in ("R3-05", "R3-06", "R3-08", "R3-09", "R3-12", "R3-13", "R3-15", "R3-16", "R3-17"):
        assert isinstance(reg.get(rid), LinearModel)
