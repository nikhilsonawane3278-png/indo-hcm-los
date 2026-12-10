"""Band lookup that respects printed inequality signs.

A value is a candidate for a band when it lies inside the band's printed
bounds. A bound printed with < or > is strict; a bound printed without a sign
(inclusivity None) admits the value. When a value is a candidate for two
bands (an unsigned shared edge) or for none (a gap between printed bands),
``prefer`` decides: "later" picks the band further down the table, "earlier"
the band further up. Printed signs are never overridden: a band whose printed
sign excludes the value is never chosen.
"""

from __future__ import annotations

from dataclasses import dataclass

from indo_hcm.refdata.schema import Band


@dataclass(frozen=True)
class BandMatch:
    band: Band
    how: str  # "inside", "shared edge", "gap"


def _admits_lower(b: Band, x: float) -> bool:
    if b.lower is None:
        return True
    if x > b.lower:
        return True
    return x == b.lower and b.lower_inclusive is not False


def _admits_upper(b: Band, x: float) -> bool:
    if b.upper is None:
        return True
    if x < b.upper:
        return True
    return x == b.upper and b.upper_inclusive is not False


def _sign_excludes(b: Band, x: float) -> bool:
    """True when a printed strict sign rules the value out of this band."""
    if b.upper is not None and b.upper_inclusive is False and x >= b.upper:
        return True
    if b.lower is not None and b.lower_inclusive is False and x <= b.lower:
        return True
    return False


def find_band(x: float, bands: tuple[Band, ...], prefer: str) -> BandMatch:
    if prefer not in ("later", "earlier"):
        raise ValueError("prefer must be 'later' or 'earlier'")
    candidates = [b for b in bands if _admits_lower(b, x) and _admits_upper(b, x)]
    if len(candidates) == 1:
        return BandMatch(candidates[0], "inside")
    if len(candidates) > 1:
        chosen = candidates[-1] if prefer == "later" else candidates[0]
        return BandMatch(chosen, "shared edge")
    # gap: neighbours are the last band entirely below x and the first band entirely above x
    below = [b for b in bands if b.upper is not None and b.upper <= x]
    above = [b for b in bands if b.lower is not None and b.lower >= x]
    options = [b for b in below[-1:] + above[:1] if not _sign_excludes(b, x)]
    if not options:
        raise ValueError(f"value {x} not covered by bands {[b.label for b in bands]}")
    chosen = options[-1] if prefer == "later" else options[0]
    return BandMatch(chosen, "gap")
