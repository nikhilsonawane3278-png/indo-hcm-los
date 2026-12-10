"""Step D (Chapter 8): reproduction of Indo-HCM 2017 worked examples 8.6.1 and 8.6.2.

Stage-wise: each printed value is compared with the engine function for that stage, fed with
the printed upstream values (so one printed error does not hide or create another). A matching
final LOS is never enough: every printed value is its own test.

Where the engine differs, the row names the manual erratum, is marked ``erratum`` and asserts
the engine's own value. The examples' fLV values (0.457, 0.885, 0.583; Table 8.7 prints 0.46,
0.88, 0.58, E8-05) are used only in the critical-gap stage here.

End to end: the presets run through ``analyze()`` with the approved defaults, and the results
that differ from the manual are pinned with their errata (E8-11, E8-12).
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

import pytest

from indo_hcm.engine.facilities.unsignalized import analyze
from indo_hcm.engine.facilities.unsignalized import calculate as calc
from indo_hcm.engine.facilities.unsignalized.policy import Chapter8Policy
from indo_hcm.engine.trace import StepTrace
from indo_hcm.refdata import ch08_registry as registry
from indo_hcm.services.examples_ch08 import CLASSES, EX1_COUNTS, EX2_COUNTS, example_1, example_2

EX = {"8.6.1": example_1(), "8.6.2": example_2()}
POLICY = Chapter8Policy()
EXAMPLE_FLV = {"RT_FROM_MAJOR": 0.457, "RT_FROM_MINOR": 0.885, "THROUGH_ON_MINOR": 0.583}  # E8-05


def r(x, places=0):
    q = Decimal(1).scaleb(-places)
    return float(Decimal(repr(x)).quantize(q, rounding=ROUND_HALF_UP))


@dataclass(frozen=True)
class Row:
    example: str
    stage: str
    key: str
    printed: float | str
    table: str
    page: str
    tol: float = 0.0
    erratum: str | None = None


# --------------------------------------------------------------------------- printed values
EX1_CELLS = {  # Table 8.11 (p. 8-15)
    1: (104, 29, 250, 77, 39, 80), 2: (623, 147, 1684, 470, 196, 172), 5: (623, 111, 2022, 682, 238, 253),
    6: (249, 98, 780, 343, 219, 156), 7: (205, 108, 691, 231, 142, 168), 9: (55, 20, 102, 40, 21, 59),
}
EX1_V = {1: 579, 2: 3227, 5: 3852, 6: 1780, 7: 1500, 9: 290}
EX2_CELLS = {  # Table 8.16 (p. 8-18)
    1: (20, 33, 37, 9, 48, 47), 2: (163, 26, 617, 132, 139, 232), 3: (36, 38, 59, 44, 83, 80),
    4: (20, 31, 182, 63, 46, 54), 5: (108, 17, 511, 195, 124, 260), 6: (36, 38, 124, 79, 19, 91),
    7: (12, 31, 78, 10, 36, 49), 8: (26, 9, 266, 44, 31, 44), 9: (7, 4, 49, 23, 43, 30),
    10: (39, 11, 52, 19, 54, 37), 11: (13, 28, 219, 86, 49, 9), 12: (72, 18, 77, 41, 27, 2),
}
EX2_V = {1: 194, 2: 1309, 3: 340, 4: 396, 5: 1215, 6: 387, 7: 216, 8: 420, 9: 156, 10: 212, 11: 404, 12: 237}
# movement: (Vc, PLV, tc, tf, a, b, capacity)  Tables 8.12-8.14 and 8.17-8.19
EX1_MOV = {1: (3852, 4.99, 3.48, 2.09, 0.8, 1.3, 334), 7: (6044, 4.94, 5.19, 3.11, 1.0, 2.16, 38)}
EX2_MOV = {1: (1215, 16.94, 3.99, 2.39, 0.8, 1.3, 707), 4: (1309, 14.32, 3.15, 1.89, 0.8, 1.3, 1075),
           7: (2460, 16.38, 5.22, 3.13, 1, 2.16, 344), 10: (2507, 15.70, 5.19, 3.11, 1, 2.16, 343),
           8: (3326, 17.25, 8.46, 5.08, 0.9, 5.04, 128), 11: (3330, 24.81, 8.67, 5.20, 0.9, 5.04, 105)}
BASE = {1: 2.7, 4: 2.7, 7: 3.8, 10: 3.8, 8: 6.8, 11: 6.8}  # Tables 8.13, 8.18

ERR_CELL_1 = {(m, "LCV"): "E8-02" for m in (2, 5, 6, 7, 9)} | {(m, "TAT"): "E8-28" for m in (2, 5, 6, 7)}
ERR_V_1 = {m: "E8-03" for m in (2, 5, 6, 7, 9)}
ERR_STAGE = {("8.6.1", "plv", 7): "E8-27", ("8.6.1", "tc", 1): "E8-07", ("8.6.1", "tc", 7): "E8-08",
             ("8.6.2", "tc", 4): "E8-11", ("8.6.2", "tc", 7): "E8-12", ("8.6.2", "tc", 10): "E8-12",
             ("8.6.2", "plv", 8): "E8-13", ("8.6.2", "plv", 11): "E8-13"}


def _rows():
    rows = []
    for ex, cells, vs, page_c, tab_c in (("8.6.1", EX1_CELLS, EX1_V, "8-15", "Table 8.11"),
                                         ("8.6.2", EX2_CELLS, EX2_V, "8-18", "Table 8.16")):
        for m, vals in cells.items():
            for cls, p in zip(CLASSES, vals):
                err = ERR_CELL_1.get((m, cls)) if ex == "8.6.1" else None
                rows.append(Row(ex, "pcu_cell", f"{m}:{cls}", p, tab_c, page_c, 0, err))
        for m, p in vs.items():
            err = ERR_V_1.get(m) if ex == "8.6.1" else None
            rows.append(Row(ex, "v", str(m), p, tab_c, page_c, 0, err))
    for ex, mov, pages in (("8.6.1", EX1_MOV, ("8-15", "8-16")), ("8.6.2", EX2_MOV, ("8-18", "8-19"))):
        t_vc, t_tc, t_c = (("Table 8.12", "Table 8.13", "Table 8.14") if ex == "8.6.1"
                           else ("Table 8.17", "Table 8.18", "Table 8.19"))
        for m, (vc, plv, tc, tf, a, b, c) in mov.items():
            rows += [Row(ex, "vc", str(m), vc, t_vc, pages[0], 1, "E8-10" if ex == "8.6.2" and m in (8, 11) and False
                         else None),
                     Row(ex, "plv", str(m), plv, t_tc, pages[1], 0.05, ERR_STAGE.get((ex, "plv", m))),
                     Row(ex, "tc_base", str(m), BASE[m], t_tc, pages[1]),
                     Row(ex, "tc", str(m), tc, t_tc, pages[1], 0.005, ERR_STAGE.get((ex, "tc", m))),
                     Row(ex, "tf", str(m), tf, t_c, pages[1], 0.005),
                     Row(ex, "a", str(m), a, t_c, pages[1]), Row(ex, "b", str(m), b, t_c, pages[1]),
                     Row(ex, "capacity", str(m), c, t_c, pages[1], 1)]
    rows += [Row("8.6.1", "vc_ratio", "1", 1.73, "Sec. 8.6.1 Step 6", "8-16", 0.005),
             Row("8.6.1", "los", "1", "F", "Sec. 8.6.1 Step 6", "8-16"),
             Row("8.6.2", "vc_ratio", "1", 0.27, "Sec. 8.6.2 Step 6", "8-19", 0.005),
             Row("8.6.2", "los", "1", "B", "Sec. 8.6.2 Step 6", "8-19"),
             Row("8.6.2", "vc_ratio", "4", 0.37, "Sec. 8.6.2 Step 6", "8-19", 0.005),
             Row("8.6.2", "los", "4", "C", "Sec. 8.6.2 Step 6", "8-19")]
    return rows


ROWS = _rows()
PRINTED_V = {"8.6.1": EX1_V, "8.6.2": EX2_V}
PRINTED_MOV = {"8.6.1": EX1_MOV, "8.6.2": EX2_MOV}
COUNTS = {"8.6.1": EX1_COUNTS, "8.6.2": EX2_COUNTS}
ROW_OF = {m.number: m.analysis_row for m in registry.get("R8-02").entries}


def engine_stage(row: Row):
    ex, inp = row.example, EX[row.example]
    mv = calc.movements()
    if row.stage == "pcu_cell":
        m, cls = row.key.split(":")
        n = COUNTS[ex][int(m)][CLASSES.index(cls)]
        return r(n * calc.pcu_factor(mv[int(m)], cls, inp.site_pcu)[0])
    m = int(row.key)
    if row.stage == "v":  # the manual totals the rounded cells
        return sum(r(n * calc.pcu_factor(mv[m], cls, inp.site_pcu)[0]) for cls, n in zip(CLASSES, COUNTS[ex][m]))
    printed_flows = {k: float(PRINTED_V[ex].get(k, 0)) for k in range(1, 13)}
    vc_p, plv_p, tc_p, tf_p, a_p, b_p, c_p = PRINTED_MOV[ex].get(m, (None,) * 7)
    if row.stage == "vc":
        return calc.conflicting_flow(StepTrace(), inp, POLICY, m, printed_flows)[0]
    if row.stage == "plv":
        terms = calc.select_conflicting_terms(inp, POLICY, m)[0]
        return calc.large_vehicle_share(StepTrace(), inp, POLICY, m, terms)
    if row.stage == "tc_base":
        return calc.gap_parameters(StepTrace(), inp.major_configuration, ROW_OF[m], "s", POLICY)[0]
    if row.stage == "tc":
        return calc.critical_gap(StepTrace(), "s", BASE[m], EXAMPLE_FLV[ROW_OF[m]], plv_p, POLICY)
    if row.stage == "tf":
        return calc.follow_up_time(StepTrace(), "s", tc_p)
    if row.stage in ("a", "b"):
        a, b = calc.capacity_factors(StepTrace(), inp.major_configuration, ROW_OF[m], "s")
        return a if row.stage == "a" else b
    if row.stage == "capacity":
        a, b = calc.capacity_factors(StepTrace(), inp.major_configuration, ROW_OF[m], "s")
        return calc.capacity(StepTrace(), "s", vc_p, tc_p, calc.follow_up_time(StepTrace(), "s", tc_p), a, b)
    if row.stage == "vc_ratio":
        return PRINTED_V[ex][m] / c_p
    if row.stage == "los":
        return calc.level_of_service(StepTrace(), "s", PRINTED_V[ex][m] / c_p, POLICY)
    raise AssertionError(row.stage)


def matches(got, row: Row) -> bool:
    if isinstance(row.printed, str):
        return got == row.printed
    return abs(got - row.printed) <= row.tol + 1e-9


def _param(row):
    marks = [pytest.mark.erratum(row.erratum)] if row.erratum else []
    return pytest.param(row, marks=marks, id=f"{row.example}-{row.stage}-{row.key}")


@pytest.mark.parametrize("row", [_param(x) for x in ROWS])
def test_printed_value(row):
    got = engine_stage(row)
    if row.erratum is None:
        assert matches(got, row), f"{row.table} p. {row.page}: printed {row.printed}, engine {got}"
    else:
        assert not matches(got, row), f"{row.erratum} no longer reproduces a difference: {got}"
        assert row.erratum in registry.ERRATA


def test_row_counts_and_errata():
    assert len([x for x in ROWS if x.example == "8.6.1"]) == 36 + 6 + 16 + 2
    assert len([x for x in ROWS if x.example == "8.6.2"]) == 72 + 12 + 48 + 4
    flagged = [x for x in ROWS if x.erratum]
    assert {x.erratum for x in flagged} == {"E8-02", "E8-03", "E8-07", "E8-08", "E8-11", "E8-12", "E8-13", "E8-27",
                                           "E8-28"}
    assert len(flagged) == 22


# --------------------------------------------------------------------------- specific checks
def test_example_1_plv_is_reproduced_by_the_unweighted_option():
    inp = EX["8.6.1"]
    terms = calc.select_conflicting_terms(inp, POLICY, 7)[0]
    u = calc.large_vehicle_share(StepTrace(), inp, Chapter8Policy(plv_weights="unweighted"), 7, terms)
    assert r(u, 2) == 4.94


def test_example_2_vc_8_11_use_four_lane_equations_despite_table_8_17_labels():
    """E8-10: Table 8.17 prints Eq 8.11/8.12 but its values are Eq 8.9/8.10."""
    flows = {k: float(EX2_V.get(k, 0)) for k in range(1, 13)}
    for m, ref in ((8, "Eq 8.9"), (11, "Eq 8.10")):
        vc, _, got_ref = calc.conflicting_flow(StepTrace(), EX["8.6.2"], POLICY, m, flows)
        assert got_ref == ref and vc == EX2_MOV[m][0]
    assert "E8-10" in registry.ERRATA


def test_unrounded_flows_within_cell_rounding_of_printed_totals():
    """The engine keeps flows unrounded; each differs from the printed total by less than 6 cell roundings."""
    for ex in ("8.6.2",):
        flows = calc.movement_flows(StepTrace(), EX[ex], POLICY)
        for m, p in EX2_V.items():
            assert abs(flows[m] - p) < 6 * 0.5


def test_printed_follow_up_time_rounding_e8_18():
    a, b = 0.8, 1.3
    with_printed_tf = calc.capacity(StepTrace(), "s", 1215, 3.99, 2.39, a, b)
    with_ratio = calc.capacity(StepTrace(), "s", 1215, 3.99, 0.6 * 3.99, a, b)
    assert r(with_printed_tf) == 708 and r(with_ratio) == 707  # printed 707


# --------------------------------------------------------------------------- end to end (approved defaults)
E2E = {"8.6.1": analyze(EX["8.6.1"]), "8.6.2": analyze(EX["8.6.2"])}


def test_end_to_end_example_1():
    res = E2E["8.6.1"]
    assert [m.movement for m in res.movements] == [1, 7]
    m1, m7 = res.movement(1), res.movement(7)
    assert m1.los == "F" and m7.los == "F"  # printed: movement 1 LOS F (v/c 1.73)
    assert r(m1.vc_ratio, 2) == 1.66  # printed 1.73 from the rounded v, PLV and tc (E8-03, E8-07)
    assert any(i.code == "site_specific" for i in res.issues)  # 2.34 convention disclosed


@pytest.mark.erratum("E8-11")
def test_end_to_end_example_2_movement_4_is_los_d():
    m4 = E2E["8.6.2"].movement(4)
    assert r(m4.tc, 2) == 3.92 and 690 < m4.capacity < 710
    assert r(m4.vc_ratio, 2) == 0.57 and m4.los == "D"  # printed: 0.37, LOS C


@pytest.mark.erratum("E8-12")
@pytest.mark.parametrize("m", [7, 10])
def test_end_to_end_example_2_movements_7_10_are_los_f(m):
    res = E2E["8.6.2"].movement(m)
    assert 6.2 < res.tc < 6.3 and res.capacity < 170 and res.vc_ratio > 1 and res.los == "F"


def test_end_to_end_example_2_movement_1_matches_printed_los():
    m1 = E2E["8.6.2"].movement(1)
    assert r(m1.vc_ratio, 2) == 0.28 and m1.los == "B"  # printed 0.27, LOS B
    assert abs(m1.capacity - 707) < 5


def test_end_to_end_example_2_rank_4():
    res = E2E["8.6.2"]
    for m in (8, 11):
        assert res.movement(m).los == "F" and res.movement(m).vc_reference in ("Eq 8.9", "Eq 8.10")
