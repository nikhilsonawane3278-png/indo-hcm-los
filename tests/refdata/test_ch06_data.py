"""Chapter 6 reference data: values, completeness, structure and sources.

Each value is checked three ways:
  1. against literal expected values written in this test (from the page images),
  2. against the independent transcription CSV (tests/refdata/data/ch06_transcription.csv),
  3. for structural sanity (ordering, completeness, units, sources).
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest

from indo_hcm.core.sources import SourceRef
from indo_hcm.refdata import ch06_signalized as ch06
from indo_hcm.refdata import registry
from indo_hcm.refdata.schema import BandTable, Coefficient, PiecewiseLinear

CSV_PATH = Path(__file__).parent / "data" / "ch06_transcription.csv"


def _transcription():
    rows = []
    with CSV_PATH.open(newline="", encoding="utf-8") as fh:
        for row in csv.reader(line for line in fh if not line.startswith("#")):
            rows.append(tuple(row))
    return rows


TRANSCRIPTION = _transcription()


# --------------------------------------------------------------------------- Table 6.3
EXPECTED_PCU = {
    "TW": (0.4, 0.16), "AUTO": (0.5, 0.21), "CAR": (1.0, None), "LCV": (1.1, 0.05),
    "HCV": (1.6, 0.16), "BUS": (1.6, 0.35), "CY": (0.3, 0.14), "CY_RICK": (1.8, None), "ADV": (4.0, None),
}


def test_table_6_3_has_exactly_nine_classes_matching_table_6_2():
    pcu = ch06.PCU.by_key()
    classes = ch06.VEHICLE_TYPES.by_key()
    assert set(pcu) == set(EXPECTED_PCU) == set(classes)
    assert [c.serial for c in ch06.VEHICLE_TYPES.entries] == list(range(1, 10))


@pytest.mark.parametrize("key,expected", sorted(EXPECTED_PCU.items()))
def test_table_6_3_pcu_and_sd(key, expected):
    entry = ch06.PCU.by_key()[key]
    assert entry.pcu == expected[0]
    assert entry.sd == expected[1]


def test_table_6_3_footnote_marks_only_on_hcv_and_bus():
    marked = {e.vehicle_class for e in ch06.PCU.entries if e.footnote_marks == "*"}
    assert marked == {"HCV", "BUS"}
    assert ch06.PCU_HEAVY_SHARE_LIMIT.value == 15
    assert "E6-17" in ch06.PCU_HEAVY_SHARE_LIMIT.errata


def test_table_6_3_passenger_car_is_base():
    car = ch06.PCU.by_key()["CAR"]
    assert car.pcu == 1.0 and car.sd_printed == "Base"


# --------------------------------------------------------------------------- Table 6.5
EXPECTED_FIS = {
    "<15": (1.133, 1.020, 1.047, 1.153, 1.180),
    "15-30": (1.067, 1.010, 1.023, 1.077, 1.090),
    "30-45": (1.044, 1.007, 1.016, 1.051, 1.060),
    "45-60": (1.033, 1.005, 1.012, 1.038, 1.045),
    "60-75": (1.027, 1.004, 1.009, 1.031, 1.036),
    "75-90": (1.022, 1.003, 1.008, 1.026, 1.030),
    "90-120": (1.017, 1.002, 1.006, 1.019, 1.023),
    ">120": (1.000, 1.000, 1.000, 1.000, 1.000),
}
FIS_CELLS = [(band, col, EXPECTED_FIS[band][i])
             for band in EXPECTED_FIS for i, col in enumerate(ch06.INITIAL_SURGE.columns)]


def test_table_6_5_has_40_cells_8_bands_5_columns():
    t = ch06.INITIAL_SURGE
    assert len(t.bands) == 8 and len(t.columns) == 5
    assert len(t.cells) == 40
    assert len(FIS_CELLS) == 40


@pytest.mark.parametrize("band,col,expected", FIS_CELLS)
def test_table_6_5_every_cell(band, col, expected):
    assert ch06.INITIAL_SURGE.value(band, col) == expected


def test_table_6_5_cells_printed_to_three_decimals():
    for printed in ch06.INITIAL_SURGE.cells.values():
        assert len(printed.split(".")[1]) == 3


def test_table_6_5_columns_non_increasing_with_green_time():
    t = ch06.INITIAL_SURGE
    for col in t.columns:
        values = [t.value(b.label, col) for b in t.bands]
        assert values == sorted(values, reverse=True), col


def test_table_6_5_factors_at_least_one():
    # Table 6.6 requirement: fis >= 1
    assert all(ch06.INITIAL_SURGE.value(b, c) >= 1.0 for (b, c) in ch06.INITIAL_SURGE.cells)


def test_table_6_5_bands_contiguous_and_edges_unspecified():
    bands = ch06.INITIAL_SURGE.bands
    for prev, nxt in zip(bands, bands[1:]):
        assert prev.upper == nxt.lower
    # Only the printed '<' and '>' carry inclusivity; shared edges are left to setting S8.
    assert bands[0].upper_inclusive is False and bands[-1].lower_inclusive is False
    for b in bands[1:-1]:
        assert b.lower_inclusive is None and b.upper_inclusive is None


def test_table_6_5_surge_ratios():
    assert ch06.SURGE_RATIO_LOW.value == 1.15
    assert ch06.SURGE_RATIO_HIGH.value == 1.35


# --------------------------------------------------------------------------- Eq 6.2
def test_eq_6_2_pieces():
    p = ch06.USF0.pieces
    assert [(x.lower, x.upper) for x in p] == [(None, 7.0), (7.0, 10.5), (10.5, None)]
    assert [(x.intercept, x.slope) for x in p] == [(630, 0), (1140, -60), (500, 0)]
    assert p[0].upper_inclusive is False  # w < 7.0
    assert p[1].lower_inclusive is True and p[1].upper_inclusive is True  # 7.0 <= w <= 10.5
    assert p[2].lower_inclusive is False  # w > 10.5


def test_eq_6_2_breakpoints_as_printed():
    # The printed relation is discontinuous at both breakpoints; stored, not smoothed.
    mid = ch06.USF0.pieces[1]
    assert mid.intercept + mid.slope * 7.0 == 720
    assert mid.intercept + mid.slope * 10.5 == 510


# --------------------------------------------------------------------------- Tables 6.7, 6.8
def test_table_6_7_bands():
    t = ch06.LOS_BY_DELAY
    assert [b.label for b in t.bands] == list("ABCDEF")
    assert [(b.lower, b.upper) for b in t.bands] == [
        (None, 20), (20, 40), (40, 65), (65, 95), (95, 130), (130, None)]
    assert [b.printed for b in t.bands] == ["20", "20 and 40", "40 and 65", "65 and 95", "95 and 130", "> 130"]
    # A to E printed without inequality signs
    for b in t.bands[:-1]:
        assert b.upper_inclusive is None
    assert t.bands[-1].lower_inclusive is False
    assert "E6-11" in t.errata


def test_table_6_8_bands_and_gaps():
    t = ch06.LOS_BY_VC
    assert [b.label for b in t.bands] == list("ABCDEF")
    assert [(b.lower, b.upper) for b in t.bands] == [
        (None, 0.45), (0.46, 0.75), (0.76, 0.95), (0.96, 1.05), (1.06, 1.10), (1.10, None)]
    gaps = [(a.upper, b.lower) for a, b in zip(t.bands, t.bands[1:]) if a.upper != b.lower]
    assert gaps == [(0.45, 0.46), (0.75, 0.76), (0.95, 0.96), (1.05, 1.06)]
    assert t.bands[0].upper_inclusive is False and t.bands[-1].lower_inclusive is False
    assert any("demand - capacity" in n for n in t.notes)


@pytest.mark.parametrize("table", [ch06.LOS_BY_DELAY, ch06.LOS_BY_VC, ch06.INITIAL_SURGE])
def test_band_tables_ordered(table):
    lows = [b.lower for b in table.bands if b.lower is not None]
    assert lows == sorted(lows)
    assert table.bands[0].lower is None and table.bands[-1].upper is None


# --------------------------------------------------------------------------- Table 6G.1 and coefficients
def test_table_6g_1():
    t = ch06.BUS_BLOCKAGE_BY_LAND_USE
    got = {c: t.value("tb", c) for c in t.columns}
    assert got == {"COMMERCIAL": 19.44, "EDUCATIONAL": 13.00, "RESIDENTIAL": 11.73,
                   "TRANSIT": 29.08, "RECREATIONAL": 16.77}


EXPECTED_COEFFICIENTS = {
    "R6-03": 15, "R6-04": 0.25, "R6-05a": 7, "R6-05b": 10.5,
    "R6-06a": 18, "R6-06b": 3, "R6-06c": 3600, "R6-06d": 200, "R6-06e": 75,
    "R6-08a": 2.5, "R6-08b": 7, "R6-08c": 3, "R6-09a": 1.15, "R6-09b": 1.35,
    "R6-13a": 0.9, "R6-13b": 0.50, "R6-13c": 900, "R6-13d": 1800, "R6-13e": 4,
    "R6-16a": 0.9, "R6-16b": 1.19, "R6-16c": 5, "R6-16d": 25,
}


@pytest.mark.parametrize("cid,expected", sorted(EXPECTED_COEFFICIENTS.items()))
def test_coefficient_values(cid, expected):
    assert registry.get(cid).value == expected


def test_every_coefficient_is_checked():
    ids = {c.id for c in ch06.COEFFICIENTS}
    assert ids == set(EXPECTED_COEFFICIENTS)


def test_table_6_4_movement_combinations():
    combos = ch06.MOVEMENT_COMBINATIONS.entries
    assert [c.movement_groups for c in combos] == [1, 2, 3]
    assert [len(c.groups) for c in combos] == [1, 2, 3]
    for c in combos:
        moves = sorted(m for g in c.groups for m in g)
        assert moves == ["L", "R", "T"]


# --------------------------------------------------------------------------- independent CSV
def _module_value(item, key, column):
    if item == "table_6_3":
        e = ch06.PCU.by_key()[key]
        return e.pcu_printed if column == "pcu" else e.sd_printed
    if item == "table_6_5":
        return ch06.INITIAL_SURGE.cells[(key, column)]
    if item == "table_6_7":
        return {b.label: b.printed for b in ch06.LOS_BY_DELAY.bands}[key]
    if item == "table_6_8":
        return {b.label: b.printed for b in ch06.LOS_BY_VC.bands}[key]
    if item == "table_6g_1":
        return ch06.BUS_BLOCKAGE_BY_LAND_USE.cells[(column, key)]
    if item == "coef":
        return registry.get(key).printed
    if item == "usf0":
        piece = {"w<7.0": 0, "7.0<=w<=10.5": 1, "w>10.5": 2}[key]
        p = ch06.USF0.pieces[piece]
        return p.intercept_printed if column == "intercept" else p.slope_printed
    raise AssertionError(f"unknown item {item}")


@pytest.mark.parametrize("item,key,column,printed,page", TRANSCRIPTION,
                         ids=[f"{r[0]}:{r[1]}:{r[2]}" for r in TRANSCRIPTION])
def test_matches_independent_transcription(item, key, column, printed, page):
    assert _module_value(item, key, column) == printed


def test_transcription_covers_all_numeric_tables():
    items = [r[0] for r in TRANSCRIPTION]
    assert items.count("table_6_3") == 18
    assert items.count("table_6_5") == 40
    assert items.count("table_6_7") == 6
    assert items.count("table_6_8") == 6
    assert items.count("table_6g_1") == 5
    assert items.count("coef") == len(EXPECTED_COEFFICIENTS)


# --------------------------------------------------------------------------- sources
def _all_with_source():
    return list(registry.all_items().values())


@pytest.mark.parametrize("item", _all_with_source(), ids=lambda i: i.id)
def test_every_item_has_chapter_6_source(item):
    src = item.source
    assert isinstance(src, SourceRef)
    assert src.chapter == 6
    assert src.manual_page.startswith("6-")
    assert src.pdf_page == 219 + int(src.manual_page.split("-")[1])
    assert src.item
    assert "Indo-HCM 2017" in src.cite()


@pytest.mark.parametrize("item", [i for i in _all_with_source() if isinstance(i, Coefficient)], ids=lambda i: i.id)
def test_every_coefficient_has_unit(item):
    assert item.unit


def test_source_pages_within_chapter_6():
    for item in registry.all_items().values():
        assert 220 <= item.source.pdf_page <= 262, item.id


def test_page_map_spot_checks():
    assert ch06.PCU.source.manual_page == "6-7" and ch06.PCU.source.pdf_page == 226
    assert ch06.INITIAL_SURGE.source.manual_page == "6-11" and ch06.INITIAL_SURGE.source.pdf_page == 230
    assert ch06.LOS_BY_DELAY.source.manual_page == "6-15"
    assert ch06.USF0.source.item == "Equation 6.2"


# --------------------------------------------------------------------------- equations
EXPECTED_EQUATIONS = [f"Eq 6.{n}" for n in range(1, 17)] + [f"Eq 6G.{n}" for n in range(1, 7)] + ["Eq 6D.1", "Eq 6D.2"]


def test_all_equations_recorded():
    assert [e.id for e in ch06.EQUATIONS] == EXPECTED_EQUATIONS


@pytest.mark.parametrize("eq", ch06.EQUATIONS, ids=lambda e: e.id)
def test_equation_cites_own_number_and_known_coefficients(eq):
    assert eq.source.item.split()[0] == "Equation"
    assert eq.source.item.split()[1] == eq.id.split()[1]
    for cid in eq.coefficient_ids:
        registry.get(cid)  # raises if unknown
    assert eq.printed_text and eq.latex


def test_equation_constants_match_coefficients():
    """Constants printed inside equations are the same as the stored coefficients."""
    text = {e.id: e.printed_text for e in ch06.EQUATIONS}
    assert "0.9 * d1" in text["Eq 6.9"] and ch06.PROGRESSION_FACTOR.printed == "0.9"
    assert text["Eq 6.10"].startswith("d1 = 0.50") and ch06.D1_CONSTANT.printed == "0.50"
    assert text["Eq 6.11"].startswith("d2 = 900T") and "4X" in text["Eq 6.11"]
    assert "1800 Qb" in text["Eq 6.12"]
    assert "w - 3(tb nB/3600)" in text["Eq 6.4"]
    assert "1.19" in text["Eq 6D.2"] and "0.9" in text["Eq 6D.1"]


# --------------------------------------------------------------------------- immutability
def test_reference_data_is_immutable():
    with pytest.raises(Exception):
        ch06.BUS_BLOCKAGE_TIME.printed = "20"  # type: ignore[misc]
    with pytest.raises(TypeError):
        registry.all_items()["R6-02"] = None  # type: ignore[index]


def test_registry_unknown_id_raises():
    with pytest.raises(KeyError):
        registry.get("R6-99")


@pytest.mark.parametrize("item", _all_with_source(), ids=lambda i: i.id)
def test_cited_errata_exist(item):
    for eid in getattr(item, "errata", ()):
        assert eid in registry.ERRATA, f"{item.id} cites unknown erratum {eid}"


def test_piecewise_and_bandtables_are_typed():
    assert isinstance(ch06.USF0, PiecewiseLinear)
    for t in ch06.BAND_TABLES:
        assert isinstance(t, BandTable)
