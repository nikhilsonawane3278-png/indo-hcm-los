"""Cross-checks between parts of Chapter 8 (no outside sources).

* Table 8.5 (summary) against Eq 8.1-8.12 (text), parsed term by term.
* Table 8.2 ranks against the movements that have conflicting-flow equations.
* Text rules on left turns (R8-27) against which equations carry left-turn terms.
"""

from __future__ import annotations

import re

import pytest

from indo_hcm.refdata import ch08_unsignalized as ch08

_TERM = re.compile(r"^(?P<coef>\d+(?:\.\d+)?)?v(?P<mov>\d+)$")


def parse(expr: str) -> dict[int, float]:
    out = {}
    for raw in expr.replace(" ", "").split("+"):
        m = _TERM.match(raw)
        assert m, raw
        out[int(m["mov"])] = float(m["coef"] or 1)
    return out


@pytest.mark.parametrize("f", ch08.CONFLICTING_FLOW, ids=lambda f: f.equation_id)
def test_table_8_5_matches_equation(f):
    cell = ch08.CONFLICTING_FLOW_TABLE.printed(str(f.subject_movement), f.configuration)
    assert parse(cell) == {t.movement: t.coefficient for t in f.terms}


@pytest.mark.parametrize("f", ch08.CONFLICTING_FLOW, ids=lambda f: f.equation_id)
def test_printed_equation_text_matches_terms(f):
    lhs, rhs = f.printed.split(" = ")
    assert lhs == f"Vc,{f.subject_movement}"
    assert parse(rhs) == {t.movement: t.coefficient for t in f.terms}


def test_ranked_movements_have_equations_and_rank_order_of_conflicts():
    ranks = {m.number: m.rank_printed for m in ch08.MOVEMENTS.entries}
    for f in ch08.CONFLICTING_FLOW:
        assert ranks[f.subject_movement] in ("2", "3", "4")
    # four-lane: rank 2 conflicts only with rank 1 through traffic; higher ranks add lower-rank streams
    four = {f.subject_movement: {t.movement for t in f.terms} for f in ch08.CONFLICTING_FLOW
            if f.configuration == ch08.FOUR_LANE}
    assert four[1] < four[7] < four[8] and four[4] < four[10] < four[11]


def test_left_turn_terms_only_in_two_lane_equations():
    """R8-27a-c: four-lane equations exclude major left turns (3, 6); two-lane rank 2 and 4 equations include them."""
    for f in ch08.CONFLICTING_FLOW:
        has_lt = any(t.movement in (3, 6) for t in f.terms)
        rank = next(m.rank_printed for m in ch08.MOVEMENTS.entries if m.number == f.subject_movement)
        assert has_lt == (f.configuration == ch08.TWO_LANE and rank in ("2", "4")), f.equation_id


def test_rank3_weights_half_only_on_four_lane():
    halves = [(f.equation_id, t.movement) for f in ch08.CONFLICTING_FLOW for t in f.terms if t.coefficient == 0.5]
    assert halves == [("Eq 8.5", 2), ("Eq 8.6", 5)]
    one_and_half = [(f.equation_id, t.movement) for f in ch08.CONFLICTING_FLOW for t in f.terms
                    if t.coefficient == 1.5]
    assert one_and_half == [("Eq 8.3", 5), ("Eq 8.4", 2)]


def test_table_8_6_and_8_7_have_same_shape_and_blanks():
    a, b = ch08.BASE_CRITICAL_GAP, ch08.LARGE_VEHICLE_FACTOR
    assert a.rows == b.rows and a.columns == b.columns
    assert all(a.is_blank(r, c) == b.is_blank(r, c) for r in a.rows for c in a.columns)


def test_example_movement_volumes_reproduce_printed_conflicting_flows():
    """Eq 8.1-8.10 with the printed movement totals reproduce Tables 8.12 and 8.17."""
    ex1 = {1: 579, 2: 3227, 5: 3852, 6: 1780, 7: 1500, 9: 290}
    ex2 = {1: 194, 2: 1309, 3: 340, 4: 396, 5: 1215, 6: 387, 7: 216, 8: 420, 9: 156, 10: 212, 11: 404, 12: 237}

    def vc(v, f):
        return sum(t.coefficient * v.get(t.movement, 0) for t in f.terms)
    four = {f.subject_movement: f for f in ch08.CONFLICTING_FLOW if f.configuration == ch08.FOUR_LANE}
    assert vc(ex1, four[1]) == 3852 and vc(ex1, four[7]) == 6044.5  # printed 6044 (v4 = 0, three-legged)
    expected2 = {1: 1215, 4: 1309, 7: 2460, 10: 2507, 8: 3326, 11: 3330}
    for mov, printed in expected2.items():
        assert abs(vc(ex2, four[mov]) - printed) <= 0.5, mov
