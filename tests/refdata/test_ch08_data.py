"""Chapter 8 reference data: values, completeness, structure and sources.

Each value is checked against
  1. the independent transcription CSV (tests/refdata/data/ch08_transcription.csv),
  2. literal expected values written in this test (from the page images),
  3. structural rules (completeness, blanks, units, sources, page mapping).
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

import pytest

from indo_hcm.core.sources import SourceRef
from indo_hcm.refdata import ch08_registry as registry
from indo_hcm.refdata import ch08_unsignalized as ch08
from indo_hcm.refdata.schema import (
    BandTable, Coefficient, EquationRecord, GridTable, LinearFlowEquation, LookupTable, Rule,
)

CSV_PATH = Path(__file__).parent / "data" / "ch08_transcription.csv"


def _transcription():
    with CSV_PATH.open(newline="", encoding="utf-8") as fh:
        return [tuple(r) for r in csv.reader(line for line in fh if not line.startswith("#"))]


TRANSCRIPTION = _transcription()
_GRIDS = {"table_8_5": ch08.CONFLICTING_FLOW_TABLE, "table_8_6": ch08.BASE_CRITICAL_GAP,
          "table_8_7": ch08.LARGE_VEHICLE_FACTOR, "table_8_8": ch08.CAPACITY_FACTORS}


def _module_value(item, row, column):
    if item == "table_8_3":
        return ch08.PCU.by_key()[row].pcu_printed
    if item in _GRIDS:
        return _GRIDS[item].printed(row, column)
    if item == "table_8_9":
        return next(b.printed for b in ch08.LOS_BY_VC.bands if b.label == row)
    if item == "coef":
        return registry.get(row).printed
    raise AssertionError(item)


@pytest.mark.parametrize("item,row,column,printed,page", TRANSCRIPTION,
                         ids=[f"{r[0]}:{r[1]}:{r[2]}" for r in TRANSCRIPTION])
def test_matches_independent_transcription(item, row, column, printed, page):
    assert _module_value(item, row, column) == printed


@pytest.mark.parametrize("item,row,column,printed,page", TRANSCRIPTION,
                         ids=[f"page:{r[0]}:{r[1]}:{r[2]}" for r in TRANSCRIPTION])
def test_transcription_page_matches_source(item, row, column, printed, page):
    src = (registry.get(row).source if item == "coef"
           else ch08.PCU.source if item == "table_8_3"
           else ch08.LOS_BY_VC.source if item == "table_8_9" else _GRIDS[item].source)
    assert src.manual_page == page


def test_transcription_covers_every_cell():
    items = [r[0] for r in TRANSCRIPTION]
    assert items.count("table_8_3") == len(ch08.PCU.entries) == 14
    assert items.count("table_8_5") == 12
    assert items.count("table_8_6") == items.count("table_8_7") == 42
    assert items.count("table_8_8") == 12
    assert items.count("table_8_9") == 6
    assert items.count("coef") == len(ch08.COEFFICIENTS)


# --------------------------------------------------------------------------- Table 8.1
def test_table_8_1_twelve_classes_in_printed_order():
    keys = [c.key for c in ch08.VEHICLE_TYPES.entries]
    assert keys == ["TW", "AUTO", "SC", "BC", "LCV", "TAT", "MAT", "BUS", "TRAC", "CY", "CY_RICK", "ADV"]
    assert [c.serial for c in ch08.VEHICLE_TYPES.entries] == list(range(1, 13))
    groups = [c.group for c in ch08.VEHICLE_TYPES.entries]
    assert groups == ["motorized"] * 9 + ["non-motorized"] * 3
    assert ch08.VEHICLE_TYPES.by_key()["CY_RICK"].notation == "CY RICK"


# --------------------------------------------------------------------------- Table 8.2 / Fig 8.8
EXPECTED_RANK = {1: "2", 2: "1", 3: "1", 4: "2", 5: "1", 6: "1", 7: "3", 8: "4", 9: "", 10: "3", 11: "4", 12: ""}
THREE_LEG = {1, 2, 5, 6, 7, 9}


def test_table_8_2_ranks_and_figure_8_8_numbering():
    moves = ch08.MOVEMENTS.entries
    assert [m.number for m in moves] == list(range(1, 13))
    assert {m.number: m.rank_printed for m in moves} == EXPECTED_RANK
    assert {m.number for m in moves if m.in_three_leg} == THREE_LEG
    assert {m.number for m in moves if m.road == "major"} == {1, 2, 3, 4, 5, 6}


def test_analysed_movements_and_their_table_rows():
    rows = {m.number: m.analysis_row for m in ch08.MOVEMENTS.entries if m.analysis_row}
    assert rows == {1: ch08.RT_MAJOR, 4: ch08.RT_MAJOR, 7: ch08.RT_MINOR, 10: ch08.RT_MINOR,
                    8: ch08.TH_MINOR, 11: ch08.TH_MINOR}
    for m in ch08.MOVEMENTS.entries:  # analysed = ranks 2-4 only (Sec. 8.5)
        assert (m.analysis_row is not None) == (m.rank_printed in ("2", "3", "4"))
        assert m.turn == {1: "RT", 2: "T", 0: "LT"}[m.number % 3]


# --------------------------------------------------------------------------- Table 8.3
EXPECTED_PCU = {"TW_MAJOR_THROUGH": 0.48, "TW_OTHER": 0.34, "AUTO": 0.98, "SC": 1.0, "BC": 1.29, "LCV": 1.7,
                "BUS": 2.29, "TAT": 2.38, "MAT": 3.06, "TRAC": 1.62, "TRAC_TRAILER": 3.13, "CY": 0.42,
                "CY_RICK": 1.29, "ADV": 3.85}


@pytest.mark.parametrize("key,value", sorted(EXPECTED_PCU.items()))
def test_table_8_3_values(key, value):
    assert ch08.PCU.by_key()[key].pcu == value


def test_table_8_3_covers_every_table_8_1_class():
    assert {e.vehicle_class for e in ch08.PCU.entries} == set(ch08.VEHICLE_TYPES.by_key())
    tw = [e for e in ch08.PCU.entries if e.vehicle_class == "TW"]
    assert [e.applies_to_printed for e in tw] == ["Through movement on major", "All other movements"]
    assert [e.key for e in ch08.PCU.entries if e.vehicle_class == "TRAC"] == ["TRAC", "TRAC_TRAILER"]


def test_no_all_heavy_vehicles_value_in_table_8_3():
    assert all(e.pcu != 2.34 for e in ch08.PCU.entries)  # E8-04: 2.34 is the examples' value only


# --------------------------------------------------------------------------- Eq 8.1-8.12
EXPECTED_FLOW = {  # (equation, configuration, subject): {movement: coefficient}
    ("8.1", "F", 1): {5: 1}, ("8.2", "F", 4): {2: 1},
    ("8.3", "T", 1): {5: 1.5, 6: 1, 7: 1}, ("8.4", "T", 4): {2: 1.5, 3: 1, 10: 1},
    ("8.5", "F", 7): {4: 1, 5: 1, 1: 1, 2: 0.5}, ("8.6", "F", 10): {1: 1, 2: 1, 4: 1, 5: 0.5},
    ("8.7", "T", 7): {4: 1, 5: 1, 1: 1, 2: 1}, ("8.8", "T", 10): {1: 1, 2: 1, 4: 1, 5: 1},
    ("8.9", "F", 8): {4: 1, 5: 1, 1: 1, 2: 1, 10: 1}, ("8.10", "F", 11): {1: 1, 2: 1, 4: 1, 5: 1, 7: 1},
    ("8.11", "T", 8): {4: 1, 5: 1, 1: 1, 2: 1, 3: 1, 10: 1},
    ("8.12", "T", 11): {1: 1, 2: 1, 4: 1, 5: 1, 6: 1, 7: 1},
}
_CFG = {"F": ch08.FOUR_LANE, "T": ch08.TWO_LANE}


def test_conflicting_flow_equations_complete_and_ordered():
    got = [(f.equation_id, f.configuration, f.subject_movement) for f in ch08.CONFLICTING_FLOW]
    assert got == [(f"Eq {e}", _CFG[c], s) for e, c, s in EXPECTED_FLOW]
    assert [f.id for f in ch08.CONFLICTING_FLOW] == [f"R8-{n:02d}" for n in range(5, 17)]


@pytest.mark.parametrize("key", list(EXPECTED_FLOW), ids=lambda k: f"Eq {k[0]}")
def test_conflicting_flow_terms(key):
    eq, cfg, subj = key
    f = next(x for x in ch08.CONFLICTING_FLOW if x.equation_id == f"Eq {eq}")
    assert {t.movement: t.coefficient for t in f.terms} == EXPECTED_FLOW[key]
    assert f.configuration == _CFG[cfg] and f.subject_movement == subj


def test_one_equation_per_analysed_movement_and_configuration():
    analysed = {m.number for m in ch08.MOVEMENTS.entries if m.analysis_row}
    for cfg in ch08.CONFIGURATIONS:
        subj = sorted(f.subject_movement for f in ch08.CONFLICTING_FLOW if f.configuration == cfg)
        assert subj == sorted(analysed)


def test_conflicting_terms_reference_existing_movements_only():
    for f in ch08.CONFLICTING_FLOW:
        assert all(1 <= t.movement <= 12 for t in f.terms)
        assert all(t.movement not in (9, 12) for t in f.terms)  # Table 8.2 note


# --------------------------------------------------------------------------- Tables 8.6 / 8.7
def test_tables_8_6_8_7_blank_cells_exactly_as_printed():
    blanks = {(r, c) for r in ch08.BASE_CRITICAL_GAP.rows for c in ch08.GAP_COLUMNS
              if ch08.BASE_CRITICAL_GAP.is_blank(r, c)}
    two = ch08.TWO_LANE
    expected = {(f"{two}|{ch08.RT_MAJOR}", c) for c in ("LCV", "BUS", "TAT_MAT")} | {
        (f"{two}|{row}", c) for row in (ch08.RT_MINOR, ch08.TH_MINOR) for c in ("BC", "LCV", "BUS", "TAT_MAT")}
    assert blanks == expected
    blanks_87 = {(r, c) for r in ch08.LARGE_VEHICLE_FACTOR.rows for c in ch08.GAP_COLUMNS
                 if ch08.LARGE_VEHICLE_FACTOR.is_blank(r, c)}
    assert blanks_87 == expected
    assert ch08.BASE_CRITICAL_GAP.value(f"{two}|{ch08.RT_MINOR}", "BC") is None


def test_standard_car_column_complete_for_both_configurations():
    """S8-3 default (SC) never hits a blank cell."""
    for t in (ch08.BASE_CRITICAL_GAP, ch08.LARGE_VEHICLE_FACTOR):
        assert all(t.value(r, "SC") is not None for r in t.rows)


def test_spot_values_used_by_worked_examples():
    four = ch08.FOUR_LANE
    assert ch08.BASE_CRITICAL_GAP.value(f"{four}|{ch08.RT_MAJOR}", "SC") == 2.7
    assert ch08.BASE_CRITICAL_GAP.value(f"{four}|{ch08.RT_MINOR}", "SC") == 3.8
    assert ch08.BASE_CRITICAL_GAP.value(f"{four}|{ch08.TH_MINOR}", "SC") == 6.8
    assert ch08.LARGE_VEHICLE_FACTOR.value(f"{four}|{ch08.RT_MAJOR}", "SC") == 0.46
    assert ch08.LARGE_VEHICLE_FACTOR.value(f"{four}|{ch08.RT_MINOR}", "SC") == 0.88
    assert ch08.LARGE_VEHICLE_FACTOR.value(f"{four}|{ch08.TH_MINOR}", "SC") == 0.58


def test_base_critical_gap_rises_with_movement_difficulty_for_four_lane():
    """Sanity of transcription: four-lane gaps increase RT major < RT minor < through minor, per column."""
    four = ch08.FOUR_LANE
    for c in ch08.GAP_COLUMNS:
        vals = [ch08.BASE_CRITICAL_GAP.value(f"{four}|{r}", c) for r in ch08.ANALYSIS_ROWS]
        assert vals == sorted(vals)


# --------------------------------------------------------------------------- Table 8.8 / Eq 8.14
EXPECTED_AB = {
    (ch08.FOUR_LANE, "a"): (0.80, 1.00, 0.90), (ch08.FOUR_LANE, "b"): (1.30, 2.16, 5.04),
    (ch08.TWO_LANE, "a"): (0.70, 0.80, 1.10), (ch08.TWO_LANE, "b"): (-0.11, 0.72, 0.72),
}


@pytest.mark.parametrize("key", list(EXPECTED_AB), ids=lambda k: f"{k[0]}|{k[1]}")
def test_table_8_8(key):
    row = f"{key[0]}|{key[1]}"
    assert tuple(ch08.CAPACITY_FACTORS.value(row, c) for c in ch08.ANALYSIS_ROWS) == EXPECTED_AB[key]


def test_only_negative_factor_is_two_lane_b_right_turn_from_major():
    """Text p. 8-13: only b for right turn from major on two-lane is negative."""
    neg = [(r, c) for r in ch08.CAPACITY_FACTORS.rows for c in ch08.ANALYSIS_ROWS
           if ch08.CAPACITY_FACTORS.value(r, c) < 0]
    assert neg == [(f"{ch08.TWO_LANE}|b", ch08.RT_MAJOR)]


def test_follow_up_and_constant():
    assert ch08.FOLLOW_UP_SHARE.value == 60 and ch08.FOLLOW_UP_SHARE.unit == "% of critical gap"
    assert ch08.SECONDS_PER_HOUR.value == 3600


def test_eq_8_14_reproduces_example_capacities_from_printed_inputs():
    """Transcription check of a, b, 3600 and 60 %: Eq 8.14 with printed tc reproduces printed capacities."""
    def cap(row, cfg, vc, tc):
        a = ch08.CAPACITY_FACTORS.value(f"{cfg}|a", row)
        b = ch08.CAPACITY_FACTORS.value(f"{cfg}|b", row)
        h = ch08.SECONDS_PER_HOUR.value
        tf = ch08.FOLLOW_UP_SHARE.value / 100 * tc
        return a * vc * math.exp(-vc * (tc - b) / h) / (1 - math.exp(-vc * tf / h))
    four = ch08.FOUR_LANE
    cases = [(ch08.RT_MAJOR, 3852, 3.48, 334), (ch08.RT_MINOR, 6044, 5.19, 38),  # Table 8.14
             (ch08.RT_MAJOR, 1215, 3.99, 707), (ch08.RT_MAJOR, 1309, 3.15, 1075),  # Table 8.19
             (ch08.RT_MINOR, 2460, 5.22, 344), (ch08.RT_MINOR, 2507, 5.19, 343),
             (ch08.TH_MINOR, 3326, 8.46, 128), (ch08.TH_MINOR, 3330, 8.67, 105)]
    for row, vc, tc, printed in cases:
        assert abs(cap(row, four, vc, tc) - printed) < 1, (row, vc, tc)


# --------------------------------------------------------------------------- Table 8.9
def test_table_8_9_bands():
    bands = [(b.label, b.lower, b.upper, b.lower_inclusive, b.upper_inclusive) for b in ch08.LOS_BY_VC.bands]
    assert bands == [("A", None, 0.15, None, False), ("B", 0.16, 0.35, None, None), ("C", 0.36, 0.55, None, None),
                     ("D", 0.56, 0.80, None, None), ("E", 0.81, 1.00, None, None), ("F", 1.00, None, False, None)]
    assert "E8-17" in ch08.LOS_BY_VC.errata


# --------------------------------------------------------------------------- equations
EXPECTED_EQUATIONS = [f"Eq 8.{n}" for n in range(1, 15)] + ["Eq 8A.1", "Eq 8C.1"]


def test_all_equations_recorded():
    assert [e.id for e in ch08.EQUATIONS] == EXPECTED_EQUATIONS


@pytest.mark.parametrize("eq", ch08.EQUATIONS, ids=lambda e: e.id)
def test_equation_cites_own_number_and_known_items(eq):
    assert isinstance(eq, EquationRecord)
    assert eq.source.item.split()[0] == "Equation"
    assert eq.source.item.split()[1] == eq.id.split()[1]
    for cid in eq.coefficient_ids:
        registry.get(cid)
    assert eq.printed_text and eq.latex and eq.variables


def test_flow_equation_records_match_structured_equations():
    for f in ch08.CONFLICTING_FLOW:
        rec = registry.get(f.equation_id)
        assert rec.printed_text == f.printed and rec.coefficient_ids == (f.id,)
        assert rec.source == f.source


def test_eq_8_14_printed_constants():
    text = registry.get("Eq 8.14").printed_text
    assert "/3600" in text and "(tc,x - b)" in text and "tf,x" in text


# --------------------------------------------------------------------------- sources and registry
ALL = list(registry.all_items().values())


@pytest.mark.parametrize("item", ALL, ids=lambda i: i.id)
def test_every_item_has_chapter_8_source(item):
    src = item.source
    assert isinstance(src, SourceRef)
    assert src.chapter == 8
    assert src.manual_page.startswith("8-")
    assert src.pdf_page == 309 + int(src.manual_page.split("-")[1])
    assert 310 <= src.pdf_page <= 334
    assert src.section
    assert "Indo-HCM 2017" in src.cite() and "Ch. 8" in src.cite()


@pytest.mark.parametrize("item", ALL, ids=lambda i: i.id)
def test_cited_errata_exist_in_chapter_8_register(item):
    for eid in getattr(item, "errata", ()):
        assert eid.startswith("E8-") and eid in registry.ERRATA


@pytest.mark.parametrize("item", [i for i in ALL if isinstance(i, Coefficient)], ids=lambda i: i.id)
def test_every_coefficient_has_unit(item):
    assert item.unit


def test_registry_contents_and_types():
    items = registry.all_items()
    assert len(items) == len(set(items))
    assert all(i.startswith(("R8-", "Eq 8")) for i in items)
    assert isinstance(registry.get("R8-17"), GridTable) and isinstance(registry.get("R8-23"), BandTable)
    assert isinstance(registry.get("R8-03"), LookupTable) and isinstance(registry.get("R8-05"), LinearFlowEquation)
    assert isinstance(registry.get("R8-28h"), Rule)
    # every checklist id R8-01..R8-29 is present (letters for rule families)
    for n in range(1, 30):
        assert any(i == f"R8-{n:02d}" or i.startswith(f"R8-{n:02d}") for i in items), n


def test_page_map_spot_checks():
    assert ch08.PCU.source.manual_page == "8-8" and ch08.PCU.source.pdf_page == 317
    assert ch08.BASE_CRITICAL_GAP.source.pdf_page == 321
    assert ch08.CAPACITY_FACTORS.source.manual_page == "8-13" and ch08.LOS_BY_VC.source.pdf_page == 322
    assert registry.get("Eq 8C.1").source.manual_page == "8-24"


def test_reference_data_is_immutable():
    with pytest.raises(Exception):
        ch08.FOLLOW_UP_SHARE.printed = "75"  # type: ignore[misc]
    with pytest.raises(TypeError):
        registry.all_items()["R8-03"] = None  # type: ignore[index]
    with pytest.raises(TypeError):
        ch08.BASE_CRITICAL_GAP.cells[("x", "y")] = "1"  # type: ignore[index]


def test_registry_unknown_id_raises():
    with pytest.raises(KeyError):
        registry.get("R6-02")  # Chapter 6 ids are not reachable through the Chapter 8 registry
