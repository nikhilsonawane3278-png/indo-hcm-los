"""Worked-example presets: Indo-HCM 2017 Examples 6.10.1 and 6.10.2.

These are the exact inputs validated in Step D (tests/facilities/signalized/test_manual_examples.py
imports them from here), so the "Load worked example" button in the app loads the validated case.
Where an input differs from what the example states, the erratum id is named beside it.
"""

from __future__ import annotations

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


EX1_NOTES = {
    "Volume convention": ("V x PHF", "E6-01: the example multiplies by PHF; Eq. 6.1 divides. Reproduced with "
                                     "S1 = example_convention (validation only)."),
    "Cycle length": (112.0, "E6-05: C = 4 x (25 + 3) s; g = G - amber = 22 s."),
}

PRESETS = {
    "6.10.1": {
        "label": "Example 6.10.1 (four-arm, one group per approach)",
        "pages": "Indo-HCM 2017, Sec. 6.10.1, pp. 6-16 to 6-19",
        "build": example_1,
        "notes": EX1_NOTES,
        "printed_result": "Intersection delay 48 s, LOS C (Table 6.12, p. 6-19)",
    },
    "6.10.2": {
        "label": "Example 6.10.2 (exclusive right-turn phases)",
        "pages": "Indo-HCM 2017, Sec. 6.10.2, pp. 6-19 to 6-22",
        "build": example_2,
        "notes": EX2_RECONSTRUCTED,
        "printed_result": "Intersection delay 36 s, LOS B (Table 6.16, p. 6-22)",
    },
}


def preset_form(key: str) -> dict:
    """Form values and settings for a worked example ("6.10.1" or "6.10.2")."""
    from indo_hcm.services.signalized_form import input_to_form

    p = PRESETS[key]
    return {"form": input_to_form(p["build"]()), "policy": EXAMPLE_POLICY.as_dict(), "label": p["label"],
            "pages": p["pages"], "printed_result": p["printed_result"],
            "notes": {k: {"value": v, "note": n} for k, (v, n) in p["notes"].items()}}
