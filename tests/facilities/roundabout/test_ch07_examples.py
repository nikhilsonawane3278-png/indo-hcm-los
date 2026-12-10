"""Chapter 7 worked examples (Sec. 7.8): intermediate values and the final LOS, with errata noted."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.roundabout import analyze
from indo_hcm.engine.facilities.roundabout.policy import Chapter7Policy
from indo_hcm.services import examples_ch07 as ex

EQ76 = Chapter7Policy(capacity_model="eq_from_table_7_6")


def test_example_7_8_1():
    v = analyze(ex.example_1()).values
    assert [round(v["qe"][a]) for a in (1, 2, 3, 4)] == pytest.approx([1517, 383, 1459, 776], abs=1)  # Table 7.10
    assert [round(v["qc"][a]) for a in (1, 2, 3, 4)] == pytest.approx([729, 1662, 378, 1263], abs=2)
    assert [v["cap"][a] for a in (1, 2, 3, 4)] == pytest.approx([2426, 1868, 2676, 2089], abs=3)  # Table 7.11
    assert v["cr"] == pytest.approx(5620, abs=5) and max(v["combos"], key=v["combos"].get) == 2  # Table 7.12
    assert v["delay"] == pytest.approx(66.28, abs=0.01) and v["los"] == "F"


def test_example_7_8_2():
    v = analyze(ex.example_2()).values
    assert [round(v["qe"][a]) for a in (1, 2, 3, 4)] == pytest.approx([1077, 512, 895, 472], abs=1)  # Table 7.15
    assert [round(v["qc"][a]) for a in (1, 2, 3, 4)] == pytest.approx([464, 1100, 215, 874], abs=1)
    assert v["delay"] == pytest.approx(18.67, abs=0.01) and v["los"] == "C"
    assert max(v["combos"], key=v["combos"].get) == 3  # combination 3, as printed
    assert v["cr"] == pytest.approx(4788, abs=2)  # printed 4663: sum error (E7-08)


def test_example_7_8_2_table_7_17_capacities_use_unrounded_model():
    v = analyze(ex.example_2(), EQ76).values
    assert [v["cap"][a] for a in (1, 2, 3, 4)] == pytest.approx([2543, 2144, 2733, 2258], abs=40)
    assert v["cap"][1] == pytest.approx(2543, abs=2) and v["cap"][3] == pytest.approx(2733, abs=4)
