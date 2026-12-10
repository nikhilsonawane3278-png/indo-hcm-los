"""Volume conversions shared by facility modules."""

from __future__ import annotations

from typing import Mapping


def to_pcu(counts: Mapping[str, float], pcu_factors: Mapping[str, float]) -> float:
    """Sum of vehicles x PCU factor. Unknown classes raise KeyError (never guessed)."""
    total = 0.0
    for cls, n in counts.items():
        total += n * pcu_factors[cls]
    return total


def peak_flow_rate(volume: float, phf: float) -> float:
    """Eq. 6.1 as printed: v = V/PHF."""
    return volume / phf


def example_convention_volume(volume: float, phf: float) -> float:
    """Volume used in Example 6.10.1: demand x PHF (erratum E6-01). Not Eq. 6.1."""
    return volume * phf
