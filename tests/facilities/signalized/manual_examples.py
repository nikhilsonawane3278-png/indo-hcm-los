"""Indo-HCM 2017 worked examples 6.10.1 and 6.10.2: inputs and every printed value.

Printed values were transcribed from the page images (Tables 6.9-6.16, pages 6-16 to 6-22).
Inputs are what each example evidently used. Where that differs from what the example
states, the difference is named by its erratum id beside the input.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.policy import Chapter6Policy

# The validated inputs live in the services layer so the app's presets are the same objects (Step E).
from indo_hcm.services.examples import (  # noqa: F401  (re-exported for the tests)
    EX2_RECONSTRUCTED,
    EXAMPLE_POLICY,
    example_1,
    example_2,
)


@dataclass(frozen=True)
class Printed:
    example: str
    quantity: str  # GroupResult field, "approach_volume", "dI", "LOS_I"
    scope: str  # group id or "intersection"
    printed: str
    table: str
    page: str
    erratum: str | None = None  # set when the engine value differs from the printed value
    corrected: str | None = None  # the engine's value at printed precision, when erratum is set
    input_note: str | None = None  # erratum explaining a reconstructed input this match depends on


def P1(q, scope, printed, table, page, **kw):
    return Printed("6.10.1", q, scope, printed, table, page, **kw)


def P2(q, scope, printed, table, page, **kw):
    return Printed("6.10.2", q, scope, printed, table, page, **kw)


E1 = ("SB", "WB", "NB", "EB")
PRINTED_EX1 = (
    [P1("v", s, v, "Table 6.9", "6-16", input_note="E6-01")
     for s, v in zip(E1, ("842", "770", "680", "528"))]
    + [P1("w", s, "7", "Table 6.11", "6-18") for s in E1]
    + [P1("usf0", s, "720", "Table 6.11", "6-18") for s in E1]
    + [P1("fbb", "SB", "1", "Table 6.11", "6-18"),
       P1("fbb", "WB", "0.903", "Table 6.11", "6-18", erratum="E6-19", corrected="0.904"),
       P1("fbb", "NB", "0.760", "Table 6.11", "6-18"), P1("fbb", "EB", "1", "Table 6.11", "6-18")]
    + [P1("fbr", s, "1", "Table 6.11", "6-18") for s in E1]
    + [P1("fis", s, v, "Table 6.11", "6-18") for s, v in zip(E1, ("1.067", "1", "1", "1"))]
    + [P1("sf", "SB", "5378", "Table 6.11", "6-18"),
       P1("sf", "WB", "4551", "Table 6.11", "6-18", erratum="E6-19", corrected="4554"),
       P1("sf", "NB", "3830", "Table 6.11", "6-18"), P1("sf", "EB", "5040", "Table 6.11", "6-18")]
    + [P1("g", s, "22", "Table 6.11", "6-18", input_note="E6-05") for s in E1]
    + [P1("capacity", s, v, "Table 6.11", "6-18") for s, v in zip(E1, ("1056", "895", "752", "990"))]
    + [P1("g_over_c", s, "0.20", "Table 6.12", "6-19") for s in E1]
    + [P1("x", s, v, "Table 6.12", "6-19", input_note="E6-01") for s, v in zip(E1, ("0.80", "0.86", "0.90", "0.53"))]
    + [P1("delay", s, v, "Table 6.12", "6-19") for s, v in zip(E1, ("45", "50", "56", "38"))]
    + [P1("los_delay", s, v, "Table 6.12", "6-19") for s, v in zip(E1, ("C", "C", "C", "B"))]
    + [P1("dI", "intersection", "48", "Table 6.12", "6-19"), P1("LOS_I", "intersection", "C", "Table 6.12", "6-19")]
)

E2 = ("EB", "SB", "NB", "WB", "SB-RT", "NB-RT")
PRINTED_EX2 = (
    [P2("approach_volume", "SB", "1310", "Table 6.13", "6-20", input_note="E6-01"),
     P2("approach_volume", "NB", "1125", "Table 6.13", "6-20", input_note="E6-01"),
     P2("approach_volume", "EB", "716", "Table 6.13 (as WB)", "6-20", input_note="E6-08"),
     P2("approach_volume", "WB", "592", "Table 6.13 (as EB)", "6-20", input_note="E6-08")]
    + [P2("w", s, v, "Table 6.15", "6-21") for s, v in zip(E2[:4], ("7", "10.5", "10.5", "7"))]
    + [P2("w", s, "3.5", "Table 6.15", "6-21", erratum="E6-06", corrected="2.5") for s in E2[4:]]
    + [P2("usf0", s, v, "Table 6.15", "6-21") for s, v in zip(E2, ("720", "510", "510", "720", "630", "630"))]
    + [P2("fbb", "EB", "0.792", "Table 6.15", "6-21", input_note="E6-07"),
       P2("fbb", "WB", "0.756", "Table 6.15", "6-21", input_note="E6-07")]
    + [P2("fbb", s, "1", "Table 6.15", "6-21") for s in ("SB", "NB", "SB-RT", "NB-RT")]
    + [P2("fbr", s, "0.762", "Table 6.15", "6-21", input_note="E6-20") for s in ("SB", "NB")]
    + [P2("fbr", s, "1", "Table 6.15", "6-21") for s in ("EB", "WB", "SB-RT", "NB-RT")]
    + [P2("fis", "EB", "1.067", "Table 6.15", "6-21", input_note="E6-08"),
       P2("fis", "WB", "1.090", "Table 6.15", "6-21", input_note="E6-08")]
    + [P2("fis", s, "1", "Table 6.15", "6-21") for s in ("SB", "NB", "SB-RT", "NB-RT")]
    + [P2("sf", s, v, "Table 6.15", "6-21") for s, v in zip(E2[:4], ("4260", "4080", "4080", "4152"))]
    + [P2("sf", s, "1575", "Table 6.15", "6-21", input_note="E6-06") for s in E2[4:]]
    + [P2("g", s, v, "Table 6.15", "6-21") for s, v in zip(E2, ("22", "42", "42", "22", "12", "12"))]
    + [P2("capacity", s, v, "Table 6.15", "6-21", input_note="E6-05")
       for s, v in zip(E2, ("852", "1558", "1558", "830", "172", "172"))]
    + [P2("g_over_c", s, v, "Table 6.16", "6-22", input_note="E6-05")
       for s, v in zip(E2, ("0.2", "0.382", "0.382", "0.2", "0.109", "0.109"))]
    + [P2("x", "EB", "0.839", "Table 6.16", "6-22", erratum="E6-21", corrected="0.840"),
       P2("x", "SB", "0.782", "Table 6.16", "6-22", input_note="E6-09"),
       P2("x", "NB", "0.649", "Table 6.16", "6-22", erratum="E6-21", corrected="0.650"),
       P2("x", "WB", "0.713", "Table 6.16", "6-22"),
       P2("x", "SB-RT", "0.534", "Table 6.16", "6-22", input_note="E6-09"),
       P2("x", "NB-RT", "0.657", "Table 6.16", "6-22", erratum="E6-21", corrected="0.655")]
    + [P2("delay", s, v, "Table 6.16", "6-22") for s, v in zip(E2, ("48", "31", "27", "42", "53", "60"))]
    + [P2("los_delay", s, v, "Table 6.16", "6-22") for s, v in zip(E2, ("C", "B", "B", "C", "C", "C"))]
    + [P2("dI", "intersection", "36", "Table 6.16", "6-22"), P2("LOS_I", "intersection", "B", "Table 6.16", "6-22")]
)


def run(example: str, policy: Chapter6Policy = EXAMPLE_POLICY):
    return analyze(example_1() if example == "6.10.1" else example_2(), policy)


def engine_value(result, row: Printed):
    if row.quantity == "dI":
        return result.intersection.delay
    if row.quantity == "LOS_I":
        return result.intersection.los
    if row.quantity == "approach_volume":
        return next(a.volume for a in result.approaches if a.approach_id == row.scope)
    g = next(g for g in result.groups if g.group_id == row.scope)
    return getattr(g, row.quantity)


def at_printed_precision(value, printed: str) -> str:
    """Engine value rounded (half up) to the number of decimals the manual printed."""
    if isinstance(value, str):
        return value
    decimals = len(printed.split(".")[1]) if "." in printed else 0
    q = Decimal(1).scaleb(-decimals)
    out = Decimal(repr(value)).quantize(q, rounding=ROUND_HALF_UP)
    return format(out, "f")


def same(engine_text: str, printed: str) -> bool:
    try:
        return Decimal(engine_text) == Decimal(printed)
    except Exception:
        return engine_text == printed
