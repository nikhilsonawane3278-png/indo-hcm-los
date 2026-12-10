"""Chapter 7 worked examples (Sec. 7.8) as engine inputs: used by the validation tests and as presets."""

from __future__ import annotations

from indo_hcm.engine.facilities.roundabout.inputs import RoundaboutInput

_COLS = ("SC", "BC", "LCV", "HV", "TW", "AUTO")


def _rows(*rows):
    return [dict(zip(_COLS, r)) for r in rows]


# Table 7.8 (Example 7.8.1, D = 66 m) and Table 7.13 (Example 7.8.2, D = 45 m), totals column omitted
EX1_ENTRY = _rows((762, 283, 5, 35, 423, 133), (174, 56, 10, 15, 128, 35), (837, 145, 15, 47, 359, 167),
                  (361, 142, 20, 27, 181, 57))
EX1_CIRC = _rows((279, 162, 12, 25, 198, 78), (978, 235, 10, 37, 380, 127), (137, 87, 8, 17, 57, 43),
                 (647, 162, 10, 47, 510, 81))
EX2_ENTRY = _rows((540, 186, 15, 25, 300, 94), (230, 76, 10, 20, 176, 48), (480, 109, 12, 28, 219, 102),
                  (221, 81, 14, 16, 113, 35))
EX2_CIRC = _rows((230, 79, 12, 11, 128, 35), (592, 134, 14, 34, 270, 126), (106, 36, 7, 5, 60, 16),
                 (400, 130, 25, 28, 300, 83))


def _build(name, d, entry, circ, **kw):
    arms = {f"entry_{i + 1}": dict(e) for i, e in enumerate(entry)} | {f"circ_{i + 1}": dict(c) for i, c in
                                                                       enumerate(circ)}
    return RoundaboutInput(name, diameter=d, **arms, **kw)


def example_1(**kw) -> RoundaboutInput:
    return _build("Indo-HCM 2017 Example 7.8.1 (66 m roundabout)", 66, EX1_ENTRY, EX1_CIRC, **kw)


def example_2(**kw) -> RoundaboutInput:
    return _build("Indo-HCM 2017 Example 7.8.2 (45 m roundabout)", 45, EX2_ENTRY, EX2_CIRC, **kw)


PRESETS = {"7.8.1": ("Example 7.8.1 (66 m diameter, four arms)", example_1),
           "7.8.2": ("Example 7.8.2 (45 m diameter, four arms)", example_2)}
