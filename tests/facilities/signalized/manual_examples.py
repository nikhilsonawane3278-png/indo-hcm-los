"""Indo-HCM 2017 worked examples 6.10.1 and 6.10.2: inputs and every printed value.

Printed values were transcribed from the page images (Tables 6.9-6.16, pages 6-16 to 6-22).
Inputs are what each example evidently used. Where that differs from what the example
states, the difference is named by its erratum id beside the input.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.facilities.signalized.inputs import (
    ApproachInput,
    MovementGroupInput,
    Phase,
    SignalizedInput,
)
from indo_hcm.engine.policy import Chapter6Policy

MG = MovementGroupInput

# Policy used to reproduce both examples: Example volume convention (S1, E6-01); every other setting default.
EXAMPLE_POLICY = Chapter6Policy(volume_basis="example_convention")


def example_1() -> SignalizedInput:
    """Example 6.10.1 (Tables 6.9, 6.10). C = 4 x (25 + 3) = 112 s (E6-05); g = G - amber = 22 s."""
    phases = tuple(Phase(f"P{i}", 25.0, 3.0) for i in range(1, 5))

    def ap(aid, demand, nB, phase, anticipation=False):
        return ApproachInput(
            id=aid, width=7.0, phf=0.9, volumes_pcu={"T": float(demand)},
            groups=(MG(aid, ("L", "T", "R"), 7.0, (phase,), effective_green=22.0),),
            bus_stop_within_75m=nB > 0, buses_per_hour=float(nB), anticipation_effect=anticipation)

    return SignalizedInput(
        name="Indo-HCM 2017 Example 6.10.1", cycle_length=112.0, phases=phases,
        approaches=(ap("SB", 935, 0, "P1", anticipation=True), ap("WB", 856, 45, "P2"),
                    ap("NB", 756, 112, "P3"), ap("EB", 587, 0, "P4")))


# Example 2 inputs as the calculation in Tables 6.15/6.16 used them
EX2_RECONSTRUCTED = {
    "EB demand": (795.0, "E6-08: Table 6.13 WB data appear under EB in Tables 6.15/6.16"),
    "WB demand": (658.0, "E6-08"),
    "EB nB": (97.0, "E6-07: fbb 0.792 corresponds to nB = 97 at w = 7 m (Table 6.13: EB 150, bus bay)"),
    "WB nB": (114.0, "E6-07: fbb 0.756 back-calculated, nB = 114 (Table 6.13: WB 145)"),
    "EB surge": ("anticipation only", "E6-08: fis 1.067 = Table 6.13 WB surge data"),
    "WB surge": ("anticipation + flare, SR 1.35", "E6-08: fis 1.090 = Table 6.13 EB surge data"),
    "RT group width": (2.5, "E6-06: Table 6.15 prints 3.5 m; SF 1575 = 2.5 x 630"),
    "SB RT share": (0.07, "E6-09: text says SB 10 %, Table 6.13 says 0.2"),
    "NB RT share": (0.10, "E6-09: text says NB 7 %, Table 6.13 says 0.22"),
    "SB/NB exclusive RT lane": (False, "E6-20: Table 6.13 says present, yet fbr is applied"),
    "Cycle length": (110.0, "E6-05: sum of greens; phases with amber sum to 122 s"),
}


def example_2() -> SignalizedInput:
    """Example 6.10.2 (Tables 6.13, 6.14) with the inputs the calculation used (EX2_RECONSTRUCTED)."""
    r = {k: v[0] for k, v in EX2_RECONSTRUCTED.items()}
    phases = (Phase("P1", 25.0, 3.0), Phase("P2", 45.0, 3.0), Phase("P3", 25.0, 3.0), Phase("P4", 15.0, 3.0))
    rtw = r["RT group width"]

    def major(aid, demand, share):
        return ApproachInput(
            id=aid, width=10.5, phf=0.9,
            volumes_pcu={"T": demand * (1 - share), "R": demand * share},
            exclusive_right_phase=True, exclusive_right_lane=r["SB/NB exclusive RT lane"],
            groups=(MG(aid, ("L", "T"), 10.5, ("P2",), effective_green=42.0),
                    MG(f"{aid}-RT", ("R",), rtw, ("P4",), effective_green=12.0)))

    eb = ApproachInput(
        id="EB", width=7.0, phf=0.9, volumes_pcu={"T": r["EB demand"]},
        groups=(MG("EB", ("L", "T", "R"), 7.0, ("P1",), effective_green=22.0),),
        bus_stop_within_75m=True, buses_per_hour=r["EB nB"], anticipation_effect=True)
    wb = ApproachInput(
        id="WB", width=7.0, phf=0.9, volumes_pcu={"T": r["WB demand"]},
        groups=(MG("WB", ("L", "T", "R"), 7.0, ("P3",), effective_green=22.0),),
        bus_stop_within_75m=True, buses_per_hour=r["WB nB"], anticipation_effect=True, flare_effect=True,
        surge_level="HIGH")
    return SignalizedInput(
        name="Indo-HCM 2017 Example 6.10.2", cycle_length=r["Cycle length"], phases=phases,
        approaches=(eb, major("SB", 1456.0, r["SB RT share"]), major("NB", 1250.0, r["NB RT share"]), wb))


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
