"""Chapter 4 errata register (E4-nn). The data in ch04_expressways.py is never corrected silently."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.errata_base import Erratum


def _l(item, page, section=None):
    return ref(4, item, page, section)


CH4_ERRATA = (
    Erratum("E4-01", "Gaps between LOS bands in Tables 4.7-4.9",
            "Density bands are printed as integers with '<' for A (A < 15, B 16-30), and v/c bands to two decimals "
            "(< 0.25, 0.26-0.50, ...), so values such as 15.5 PCU/km or 0.255 fall between bands.",
            (_l("Table 4.7", 13, "4.7"), _l("Table 4.8", 13, "4.7"), _l("Table 4.9", 14, "4.7")), "ambiguity",
            "Setting S4-4: worse LOS (default) or better LOS.", ("R4-14", "R4-15", "R4-16", "R4-17", "R4-18", "R4-19")),
    Erratum("E4-02", "LOS F row missing from Tables 4.7-4.9",
            "The tables stop at LOS E (v/c 0.94-1.00). Annexure 4F describes LOS F as breakdown flow when demand "
            "exceeds capacity.", (_l("Table 4.7", 13, "4.7"), _l("Annexure 4F", 33, "4F")), "omission",
            "Setting S4-7 (single option): v/c above 1.00, or density above the printed E row, is LOS F, labelled "
            "'(Annexure 4F)'.", ("R4-14", "R4-15", "R4-16", "R4-17", "R4-18", "R4-19", "S4-7")),
    Erratum("E4-03", "Downgrade capacity: 3 % reduction in the text, 1.7 % in Table 4.6",
            "Sec. 4.5.2.2 says down gradients up to 3.5 % reduce capacity by 3 %; Table 4.6 gives 7370 against "
            "7500 (1.7 %). The upgrade figures agree (5245/7500 = 30 %).",
            (_l("Section 4.5.2.2", 8, "4.5.2.2"), _l("Table 4.6", 12, "4.6.2")), "conflict",
            "Six-lane interurban sections use Table 4.6 (where it was measured); other carriageways use the text "
            "percentages, with a warning (S4-3, D4-3).", ("R4-06b", "R4-07a", "S4-3")),
    Erratum("E4-04", "Lane-capacity example labels a four-lane urban expressway as six-lane",
            "'... six-lane divided section becomes, 2300*3 = 6900 PCU/hour/direction and six-lane divided section "
            "becomes, 2300*2 = 4600' - the second is the four-lane section.", (_l("Section 4.5.2.1", 8, "4.5.2.1"),),
            "printing", "Lane capacity x lanes per direction.", ("R4-05",)),
    Erratum("E4-05", "Se proportions called 'percentage composition'; equation number 4.11 used twice",
            "Example 4.9.1 defines p as 'percentage composition' but the equations need proportions (fractions); "
            "'Equation 4.11' is both the urban Se equation and the six-lane speed-flow equation.",
            (_l("Section 4.9.1", 16, "4.9.1"), _l("Equation 4.11", 10, "4.5.3.1"), _l("Equation 4.11", 11, "4.6.1")),
            "printing", "Proportions (fractions) are used; the urban Se equation is cited as Eq 4.11 (p. 4-10).",
            ("R4-10", "R4-13")),
    Erratum("E4-06", "PCU choice by v/c is circular and stops at v/c 0.9",
            "PCU values are to be chosen from the v/c ratio, which itself needs the PCU flow; no rule is given above "
            "v/c 0.9.", (_l("Section 4.5.3.1", 9, "4.5.3.1"),), "ambiguity",
            "Setting S4-2: medians (default, as Example 4.9.1) or one pass of the v/c rule using the v/c from the "
            "medians; above 0.9 the median is kept with a warning.", ("R4-09", "S4-2")),
    Erratum("E4-07", "Which v/c thresholds apply to carriageways not in Tables 4.7-4.9 is not stated",
            "Sec. 4.7 says to use v/c for other carriageways, but Tables 4.7-4.9 give different v/c bands.",
            (_l("Section 4.7", 13, "4.7"),), "omission",
            "Decision D4-4: interurban carriageways other than four-lane use the Table 4.8 v/c bands; urban "
            "carriageways other than eight-lane use Table 4.9. Disclosed on the step.", ("R4-20", "S4-6")),
    Erratum("E4-08", "Example 4.9.1: printed Se 1.84 does not follow Eq 4.8",
            "Eq 4.8 with the stated volumes gives Se = 1.805 (1.816 with whole-percent proportions); the example "
            "prints 1.84 and Q = 3613.", (_l("Section 4.9.1", 15, "4.9.1"),), "inconsistency",
            "Eq 4.8 as printed. The test records the printed values and the LOS (C by density either way).",
            ("R4-10",), "step-D validation"),
    Erratum("E4-09", "Example 4.9.1: v/c 0.72 called LOS C",
            "Table 4.7 puts v/c 0.71-0.93 in LOS D; the density (3613/80 = 45) is LOS C.",
            (_l("Section 4.9.1", 16, "4.9.1"),), "inconsistency",
            "LOS from density (Sec. 4.7) = C; the v/c LOS is shown separately.", ("R4-14", "R4-15"),
            "step-D validation"),
    Erratum("E4-10", "Example 4.9.1: table reference and arithmetic typos",
            "Capacity 'refer Table 4.5' (Table 4.2); volume printed 1966 and 1964; 3613 and 3614; additional traffic "
            "'(5000 - 3614) = 1316' then '1386/1.84'.", (_l("Section 4.9.1", 16, "4.9.1"),), "printing",
            "None needed.", ("R4-03a",), "step-D validation"),
    Erratum("E4-11", "Example 4.9.1 Method 2 uses LCV PCU 3.15 and converts back with Se",
            "Table 4.4 gives the interurban LCV median as 3.2; the example uses 3.15, and converts spare PCU capacity "
            "back to vehicles with Se 1.84 from Method 1.", (_l("Section 4.9.1", 17, "4.9.1"),), "inconsistency",
            "Medians used; the test applies 3.15 as a site PCU to reproduce the printed 3499.", ("R4-08a",),
            "step-D validation"),
    Erratum("E4-12", "Problem 4.9.3 typos",
            "Case 1 says three lanes give '7650 PCU/hour/direction' (7500); Case 4 states K = 20 per cent but "
            "computes with 0.10; lane counts 'Refer Table 4.3' (a vehicle table).",
            (_l("Section 4.9.3", 18, "4.9.3"), _l("Section 4.9.3", 19, "4.9.3")), "printing",
            "Case 4 is validated with K = 0.10 as computed.", ("R4-24",), "step-D validation"),
    Erratum("E4-13", "Speed-flow equations do not reproduce the tabulated capacities",
            "The speed-flow equations of Figures 4.5-4.7 (Eq 4.11-4.15) give maxima that differ from Table 4.2/4.6 "
            "(e.g. about 4821 against 5000 for four lanes).", (_l("Section 4.6.1", 11, "4.6.1"),
                                                               _l("Table 4.6", 12, "4.6.2")),
            "inconsistency", "Capacities are taken from Tables 4.2 and 4.6; the speed-flow equations are not used.",
            ("R4-03a", "R4-03b")),
    Erratum("E4-14", "Grade effect measured on six-lane interurban sections only",
            "Table 4.6 gives grade capacities for six-lane interurban sections at +/-3.5 % only; application to "
            "other carriageways or to grades between 2 % and 3.5 % is not stated.",
            (_l("Section 4.6.2", 12, "4.6.2"),), "omission",
            "Grade is an input category (level, +3.5 %, -3.5 %); other carriageways use the Sec. 4.5.2.2 "
            "percentages with a warning (S4-3).", ("R4-06a", "R4-06b", "S4-3")),
)


def by_id() -> dict[str, Erratum]:
    out = {e.id: e for e in CH4_ERRATA}
    if len(out) != len(CH4_ERRATA):
        raise ValueError("duplicate Chapter 4 erratum id")
    return out
