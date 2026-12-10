"""B1 and B5: grouping against Table 6.4 and group volume."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.facilities.signalized.movement_groups import default_groups, table_6_4_pattern

from .conftest import approach, group, intersection


@pytest.mark.parametrize("el,er,ep,expected", [
    (False, False, False, (("L", "T", "R"),)),                 # Table 6.4 S.No. 1
    (True, False, False, (("L",), ("T", "R"))),                # S.No. 2
    (True, True, False, (("L",), ("T",), ("R",))),             # S.No. 3
    (False, False, True, (("L", "T"), ("R",))),                # Sec. 6.5.4.1: RT phase without RT lane
    (True, False, True, (("L",), ("T",), ("R",))),
    (False, True, False, None),                                # not a printed pattern
])
def test_default_groups(el, er, ep, expected):
    assert default_groups(el, er, ep) == expected


def test_pattern_group_counts():
    assert table_6_4_pattern(False, False).movement_groups == 1
    assert table_6_4_pattern(True, False).movement_groups == 2
    assert table_6_4_pattern(True, True).movement_groups == 3


def test_group_volume_is_sum_of_movements():
    # L 90 + T 450 + R 108 = 648 PCU/h -> v = 648/0.9 = 720 per Eq. 6.1
    inp = intersection(approaches=(approach(volumes={"L": 90.0, "T": 450.0, "R": 108.0}),))
    r = analyze(inp)
    assert r.groups[0].v == pytest.approx(720)
    b5 = [s for s in r.trace.steps if s.step_id == "B5"][0]
    assert b5.result == pytest.approx(720)


def test_b1_notes_when_groups_differ_from_pattern():
    a = approach(groups=(group(id="A", movements=("L", "T"), width=4.0), group(id="B", movements=("R",), width=3.0)))
    r = analyze(intersection(approaches=(a,)))
    b1 = [s for s in r.trace.steps if s.step_id == "B1"][0]
    assert "differ" in b1.notes[0]
