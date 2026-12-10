"""Cross-checks between parts of the manual (no outside sources).

Table 6.5 vs Annexure 6G: every non-final row of Table 6.5 is reproduced to the
printed 3 decimals by Eq. 6G.5 (flare + anticipation; anticipation only with
SR = 1) and Eq. 6G.6 (flare only), with TR = 2 s and TU = the upper limit of the
green-time band. TR = 2 s is read from Figure 6G.1 and its text ("flow is
starting 2 seconds ahead of green initiation", p. 6-42). This is a consistency
check of the transcription only; the engine uses Table 6.5 (setting S7).

Two cells fall exactly on a rounding tie (the exact value ends in 5 at the 4th
decimal), and the manual rounds them in opposite directions:
  90-120 / FLARE_LOW: exact 1.0025, printed 1.002 (rounded down)
  90-120 / BOTH_HIGH: exact 1.0225, printed 1.023 (rounded up)
Both printed values are within the rounding tie, so they are accepted as
consistent; the engine uses the printed values unchanged.
"""

from __future__ import annotations

from decimal import ROUND_HALF_DOWN, ROUND_HALF_UP, Decimal

import pytest

from indo_hcm.refdata import ch06_signalized as ch06

TR = Decimal("2")
SR = {"LOW": Decimal("1.15"), "HIGH": Decimal("1.35")}


def _derived(column: str, tu: Decimal) -> Decimal:
    r = TR / tu
    if column == "ANTICIPATION":
        return 1 + r  # Eq 6G.5 with SR = 1
    kind, level = column.split("_")
    if kind == "FLARE":
        return 1 + r * (SR[level] - 1)  # Eq 6G.6
    return (tu + SR[level] * TR) / tu  # Eq 6G.5


TIES = {("90-120", "FLARE_LOW"): Decimal("1.0025"), ("90-120", "BOTH_HIGH"): Decimal("1.0225")}


def test_only_the_two_known_ties():
    ties = []
    for band, column in CASES:
        upper = next(b.upper for b in ch06.INITIAL_SURGE.bands if b.label == band)
        exact = _derived(column, Decimal(str(upper)))
        if (exact * 10000) % 10 == 5 and exact == exact.quantize(Decimal("0.0001")):
            ties.append((band, column))
    assert sorted(ties) == sorted(TIES)


CASES = [(b.label, c) for b in ch06.INITIAL_SURGE.bands if b.upper is not None
         for c in ch06.INITIAL_SURGE.columns]


@pytest.mark.parametrize("band,column", CASES)
def test_table_6_5_reproduced_from_annexure_6g(band, column):
    upper = next(b.upper for b in ch06.INITIAL_SURGE.bands if b.label == band)
    exact = _derived(column, Decimal(str(upper)))
    printed = Decimal(ch06.INITIAL_SURGE.cells[(band, column)])
    if (band, column) in TIES:
        assert exact == TIES[(band, column)]
        assert printed in (exact.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP),
                           exact.quantize(Decimal("0.001"), rounding=ROUND_HALF_DOWN))
    else:
        assert exact.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP) == printed


def test_case_count():
    assert len(CASES) == 35  # the '> 120' row is printed as 1.000 throughout


def test_usf0_pieces_consistent_with_example_values():
    # Examples print USF0 = 720 at w = 7 m and 510 at w = 10.5 m (Tables 6.11, 6.15)
    mid = ch06.USF0.pieces[1]
    assert mid.intercept + mid.slope * 7 == 720
    assert mid.intercept + mid.slope * 10.5 == 510
    assert ch06.USF0.pieces[0].intercept == 630
