"""Chapter 9 errata register (E9-nn). The data in ch09_pedestrian.py is never corrected silently."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.errata_base import Erratum


def _l(item, page, section=None):
    return ref(9, item, page, section)


CH9_ERRATA = (
    Erratum("E9-01", "Crosswalk PLOS has no predictive model",
            "Table 9.11 classifies the average pedestrian delay observed in the field; the chapter gives no way to "
            "compute it from traffic.", (_l("Section 9.7.2.2", 14, "9.7.2.2"),), "omission",
            "Field data entry: the user enters observed delays (or their average).", ("R9-12",)),
    Erratum("E9-02", "LOS F printed as 'Variable' or '-'",
            "Tables 9.10, 9.12 and 9.13 give no numeric F limit for flow (and none for stairway speed/space).",
            (_l("Table 9.10", 12, "9.7.1"), _l("Table 9.12", 13, "9.7.1")), "omission",
            "Flow above the E upper limit (or speed/space at or below the E lower limit) is F, labelled as the "
            "software's reading (D9-3).", ("R9-05a", "R9-07a", "R9-07b", "R9-07c", "R9-08a")),
    Erratum("E9-03", "Commercial footpath D and E overlap",
            "Table 9.10 commercial: D '> 30-47' and E '> 41-69' overlap between 41 and 47 ped/min/m.",
            (_l("Table 9.10", 12, "9.7.1"),), "conflict", "Setting S9-2: worse LOS (E) by default in the overlap.",
            ("R9-05a", "S9-2")),
    Erratum("E9-04", "Crosswalk A/B share 5 s; gaps 10-11, 25-26, 45-46 s",
            "Table 9.11: A '≤5', B '5 - 10', C '11 - 25' ...", (_l("Table 9.11", 13, "9.7.1"),), "ambiguity",
            "Setting S9-2: worse LOS (default) or better LOS.", ("R9-06", "S9-2")),
    Erratum("E9-05", "FOB space: B upper 4.9 against A '≥ 4.89'",
            "Table 9.13 space column overlaps between 4.89 and 4.9 m2/ped.", (_l("Table 9.13", 13, "9.7.1"),),
            "printing", "Setting S9-2 decides the overlap.", ("R9-08c",)),
    Erratum("E9-06", "Example Problem 3: residential footpath with commercial weights; arithmetic line",
            "The problem is a residential footpath but uses the commercial Ai of Table 9E.5 (3.48, 3.35 ...); the "
            "expanded sum lists nine products. The total 98.71 is correct for the commercial weights.",
            (_l("Example Problem 3", 19, "9.9.3"),), "inconsistency",
            "The weights follow the land use chosen; the preset reproduces the printed 98.71 with commercial "
            "weights and notes that residential weights give a different index.", ("R9-11",)),
    Erratum("E9-07", "Example Problem 4: 2.18 x 2 printed as 1.36; WI 32 then 'Walkability Index of 33'",
            "The expanded sum prints 1.36 for 2.18 x 2 = 4.36; the total 32.42 is correct. QOS E either way.",
            (_l("Example Problem 4", 20, "9.9.4"),), "printing", "Software 32.42.", ()),
    Erratum("E9-08", "Example Problem 2 design flow rate",
            "The widening uses 30 ped/min/m 'assumed' within LOS C (> 26-32); no rule for the design flow rate is "
            "given.", (_l("Example Problem 2", 18, "9.9.2"),), "omission",
            "Design flow rate is an input; if blank the upper limit of the target LOS band is used (D9-5).", ()),
    Erratum("E9-09", "Stairway effective width and the PLOS measure",
            "Figure 9.15 asks for the effective width of a stairway but Table 9.7 has no stairway obstacles, and "
            "Tables 9.12/9.13 give flow, speed and space without saying which governs.",
            (_l("Section 9.7.2.3", 15, "9.7.2.3"), _l("Table 9.12", 13, "9.7.1")), "ambiguity",
            "Effective width = width - Table 9.7 shy distances of the edges entered (none by default). Setting S9-3: "
            "flow governs (default, as in the flow charts); option: worse of the measures given.", ("R9-14", "S9-3")),
    Erratum("E9-10", "Growth of pedestrian flow",
            "Example Problem 1 grows the 15-min count by 3 % for one year; no growth formula is printed.",
            (_l("Example Problem 1", 17, "9.9.1"),), "omission",
            "Compound growth count x (1 + r)^n (equal to the example for n = 1), labelled as the software's rule.", ()),
)


def by_id() -> dict[str, Erratum]:
    out = {e.id: e for e in CH9_ERRATA}
    if len(out) != len(CH9_ERRATA):
        raise ValueError("duplicate Chapter 9 erratum id")
    return out
