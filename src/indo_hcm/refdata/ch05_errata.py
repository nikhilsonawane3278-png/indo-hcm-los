"""Chapter 5 errata register (E5-nn). The data in ch05_urban_roads.py is never corrected silently."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.errata_base import Erratum


def _l(item, page, section=None):
    return ref(5, item, page, section)


CH5_ERRATA = (
    Erratum("E5-01", "Se proportions called 'percentage composition'",
            "Eq 5.2/5.3 define PTW etc. as 'percentage composition', but Example 5.5.1 substitutes fractions "
            "(0.360 for 36 %).", (_l("Section 5.4.3", 7, "5.4.3"), _l("Example 5.5.1", 19, "5.5")), "definition",
            "Proportions (fractions) are used, as in the example.", ("R5-05", "R5-06")),
    Erratum("E5-02", "Design service volume: LOS C ratio 0.70 in Table 5.4, 0.75 in Table 5.7",
            "Table 5.4 DSV = 0.70 x capacity for every road type, and the text says the DSV is 'presented in Table "
            "5.6 and Table 5.7'; the LOS C upper v/c in Table 5.7 is 0.75 (Table 5.6: 0.70).",
            (_l("Table 5.4", 12, "5.4.4"), _l("Section 5.4.4.2", 10, "5.4.4"), _l("Table 5.7", 14, "5.4.6")),
            "conflict", "Design and spare-capacity checks use the Table 5.4 DSV as printed (as Examples 5.5.3 and "
                        "5.5.4). With side friction or Eq 5.4 capacity the DSV is the same 0.70 share of the capacity "
                        "(D5-6).", ("R5-10a", "R5-10b", "R5-10c", "R5-10d", "R5-10e")),
    Erratum("E5-03", "Gaps between LOS bands in Tables 5.6 and 5.7",
            "v/c bands are printed to two decimals (< 0.35, 0.36-0.55; 0.45/0.46; 0.75/0.76; 0.85/0.86) and the "
            "percentage-of-FFS bands as integers (> 89, 88-55; 22/'< 22'), so intermediate values fall between bands.",
            (_l("Table 5.6", 14, "5.4.6"), _l("Table 5.7", 14, "5.4.6")), "ambiguity",
            "Setting S5-4: worse LOS (default) or better LOS.", ("R5-14", "R5-15", "R5-16", "R5-17", "S5-4")),
    Erratum("E5-04", "Validity range of Eq 5.4: 40-80 km/h in the text, 55-75 km/h in Table 5.5",
            "The text says operating speeds vary from 40 to 80 km/h and the equation is valid in that range; Table "
            "5.5 tabulates 55-75 km/h only.", (_l("Section 5.4.5", 12, "5.4.5"), _l("Table 5.5", 12, "5.4.5")),
            "conflict", "Eq 5.4 is applied within 40-80 km/h; outside it the calculation stops; 40-55 and 75-80 km/h "
                        "carry a warning.", ("R5-12", "R5-13a", "R5-13b")),
    Erratum("E5-05", "Parking factor tables cited as Tables 5.8 and 5.9",
            "Sec. 5.4.7.1 says to use 'Table 5.8' for long-term and 'Table 5.9' for short-term parking; the factor "
            "tables are 5.9 (length occupied) and 5.10 (manoeuvres). Table 5.8 is the LOS illustration.",
            (_l("Section 5.4.7.1", 17, "5.4.7.1"),), "printing",
            "Long-term parking uses Table 5.9; short-term parking uses Table 5.10.", ("R5-19", "R5-20", "R5-24")),
    Erratum("E5-06", "Table 5.3 two-lane cycle rickshaw: '1.80' in the range column, median '-'",
            "Table 5.2 (undivided) prints range '-' and median 1.80 for the same vehicle; the Table 5.3 entry appears "
            "shifted one column.", (_l("Table 5.3", 6, "5.4.2"), _l("Table 5.2", 5, "5.4.2")), "printing",
            "No Table 5.3 median is read for it; the missing-PCU rule (S5-3) then takes the Table 5.2 undivided "
            "median 1.80, with a warning.", ("R5-04a",)),
    Erratum("E5-07", "No PCU for some vehicle types ('-', insufficient sample)",
            "MAT on undivided roads, TT on ten-lane roads, bicycles and cycle rickshaws on eight- and ten-lane roads "
            "have no median in Table 5.3 (MAT also none in Table 5.2 undivided).",
            (_l("Table 5.2", 5, "5.4.2"), _l("Table 5.3", 6, "5.4.2")), "omission",
            "Setting S5-3: use the Table 5.2 median of the same road group with a warning (default), or stop; a "
            "site PCU entered by the user always takes precedence. A class with no value anywhere stops the "
            "calculation.", ("R5-03a", "R5-04a", "R5-04d", "R5-04e", "S5-3")),
    Erratum("E5-08", "Example 5.5.1 Method 1 arithmetic",
            "Row 'Mini Bus 44 x 2.16 = 101' (95.04); the rows printed sum to 3214 and the exact sum is 3205.6, but "
            "the total is printed 3153 PCU/h.", (_l("Example 5.5.1", 18, "5.5"),), "printing",
            "Software 3205.6 PCU/h (v/c 0.763, LOS D by Table 5.7). "
            "The example's LOS C uses the Se flow (Method 2), which reproduces (3027 PCU/h, v/c 0.72).", ()),
    Erratum("E5-09", "Example 5.5.1 cites Table 5.3 for capacity and 'Table 7' for LOS",
            "The capacity 4200 PCU/h is in Table 5.4 and the LOS table is Table 5.7.",
            (_l("Example 5.5.1", 19, "5.5"),), "printing", "Table 5.4 and Table 5.7 are cited.", ()),
    Erratum("E5-10", "Example 5.5.2: MAT row 12 x 5.90 printed 710; wrong PCU column and table",
            "12 x 5.90 = 70.8, not 710, so the total is 4587 (not 5228) and v/c = 0.67 (LOS C), not 0.77 (LOS D). The "
            "mini bus value 2.61 is from the ten-lane column (eight-lane: 2.16); the text cites Tables 5.1/5.2 for "
            "PCU and Table 5.6 (undivided) for LOS.", (_l("Example 5.5.2", 20, "5.5"), _l("Example 5.5.2", 21, "5.5")),
            "inconsistency", "Software uses Table 5.3 eight-lane medians and Table 5.7: 4582.1 PCU/h, v/c 0.674, LOS "
                             "C. The test records the printed D as a manual error.", ()),
    Erratum("E5-11", "Example 5.5.3: TAT PCU 3.22 in the formula, 3.90 in the table; 'Table 5.1'",
            "The worked line uses 15 x 3.22 while the table row uses 3.90; the total 1971 follows 3.90. 'Table 5.1' "
            "is Table 5.2.", (_l("Example 5.5.3", 21, "5.5"), _l("Example 5.5.3", 22, "5.5")), "printing",
            "Table 5.2 divided median 3.90 is used; total 1971 reproduces.", ()),
    Erratum("E5-12", "Example 5.5.4 PCU values and arithmetic",
            "The text cites Table 5.2 but uses the Table 5.3 four-lane column, except mini bus 2.29 and LCV 2.28 "
            "(Table 5.3: 2.10 and 2.30); 75 x 5.10 is printed 380 (382.5); the total 1459 becomes 1457 in the last "
            "line; 'vide Table 5.11' should be Table 5.4.", (_l("Example 5.5.4", 23, "5.5"),), "inconsistency",
            "Software uses Table 5.3 four-lane medians: 1453.7 PCU/h and 436.3 PCU/h spare to the DSV (printed 1459 "
            "and 433).", ()),
    Erratum("E5-13", "LOS measure: density in the definition, v/c and % of FFS in the tables",
            "Sec. 5.2.2 defines LOS for basic segments by density (PCU/km); Tables 5.6/5.7 give v/c and percentage of "
            "free-flow speed, and the examples use v/c only. How to combine the two columns is not stated.",
            (_l("Section 5.2.2", 3, "5.2.2"), _l("Table 5.7", 14, "5.4.6")), "ambiguity",
            "Setting S5-5: v/c (default, as the examples); percentage of FFS or the worse of the two as options. "
            "Density is not used (no density table).", ("R5-14", "R5-15", "R5-16", "R5-17", "S5-5")),
)


def by_id() -> dict[str, Erratum]:
    out = {e.id: e for e in CH5_ERRATA}
    if len(out) != len(CH5_ERRATA):
        raise ValueError("duplicate Chapter 5 erratum id")
    return out
