"""Register of known errors, inconsistencies, ambiguities and omissions in Indo-HCM 2017 Chapter 8.

Policy (approved 2026-12-10): the software never silently corrects the manual.
E8-01 to E8-23 are the items of the approved Chapter 8 checklist; E8-24 onwards
were found in the Step A recheck against the page images. Reference-data
entries in ``ch08_unsignalized.py`` cite these ids in their ``errata`` field.

This register is separate from the Chapter 6 register (``errata.py``); only
the record type is shared (``errata_base.py``).
"""

from __future__ import annotations

from indo_hcm.core.sources import ch8
from indo_hcm.refdata.errata_base import CLASSES, Erratum

__all__ = ["CLASSES", "Erratum", "CH8_ERRATA", "by_id"]

_E = Erratum

CH8_ERRATA: tuple[Erratum, ...] = (
    _E("E8-01", "Example 1 table titled 'Four-Legged' for a three-legged case",
       "Table 8.10 is titled 'Observed Turning Traffic on a Four-Legged Intersection', but the example, its type line "
       "('3 - approach intersection') and its figure are three-legged.",
       (ch8("Table 8.10", 14, section="8.6.1"),), "printing",
       "None needed. The validation test treats Example 1 as three-legged."),
    _E("E8-02", "Example 1 LCV cells of Table 8.11 do not equal count x 1.70",
       "Printed LCV PCU for movements 2, 5, 6, 7, 9: 196, 238, 219, 142, 21. Table 8.10 counts x 1.70 "
       "(Table 8.3) give 141, 172, 158, 102, 15. Movement 1 (23 x 1.70 = 39) is correct.",
       (ch8("Table 8.11", 15, section="8.6.1"), ch8("Table 8.3", 8, section="8.5.2")), "inconsistency",
       "Engine uses Table 8.3. The Step D test checks every cell and marks these five as erratum.",
       ("R8-03",)),
    _E("E8-03", "Example 1 movement totals differ from a Table 8.3 recomputation",
       "Printed v1, v2, v5, v6, v7, v9 = 579, 3227, 3852, 1780, 1500, 290; recomputed from Table 8.10 with Table 8.3 "
       "(and 2.34 for heavy vehicles): 579.84, 3235.04, 3860.27, 1782.56, 1502.53, 290.81. The differences are "
       "consistent with unrounded two-wheeler PCUs of about 0.4737 and 0.3365 instead of 0.48 and 0.34.",
       (ch8("Table 8.11", 15, section="8.6.1"),), "inconsistency",
       "Downstream validation stages start from the printed totals; the engine's own totals are recorded beside them.",
       ("R8-03",)),
    _E("E8-04", "'All Heavy Vehicles' PCU 2.34 is not in Table 8.3",
       "Both examples convert an 'All Heavy Vehicles' class at 2.34 PCU. Table 8.3 gives Buses 2.29, "
       "Two / Three Axle HCVs 2.38, Multi Axle HCVs 3.06 and no combined value.",
       (ch8("Table 8.11", 15, section="8.6.1"), ch8("Table 8.16", 18, section="8.6.2"),
        ch8("Table 8.3", 8, section="8.5.2")), "inconsistency",
       "S8-11 (approved): inputs use Table 8.3 classes only; 2.34 is used only inside the validation tests, disclosed.",
       ("R8-03", "S8-11")),
    _E("E8-05", "Examples use more precise fLV than Table 8.7",
       "Tables 8.13 and 8.18 use fLV 0.457, 0.885 and 0.583; Table 8.7 prints 0.46, 0.88 and 0.58 for the same cells "
       "(four-lane divided, Standard Car).",
       (ch8("Table 8.13", 16, section="8.6.1"), ch8("Table 8.18", 19, section="8.6.2"),
        ch8("Table 8.7", 12, section="8.5.4")), "inconsistency",
       "S8-4 (approved): engine uses Table 8.7; the example values are used only inside validation tests, disclosed.",
       ("R8-19", "Eq 8.13", "S8-4")),
    _E("E8-06", "PLV defined as a proportion, used as a percentage",
       "The legend and the list of symbols call PLV a proportion, but every worked example enters it as a percentage "
       "(4.99, 16.94). With a proportion, ln(PLV) is negative and the critical gap falls below the base value "
       "(for example 1.32 s).",
       (ch8("Equation 8.13 legend", 12, section="8.5.4"), ch8("Table 8.13", 16, section="8.6.1")), "definition",
       "S8-1 (approved): percent, disclosed in the step trace; the proportion reading is a diagnostic only.",
       ("Eq 8.13", "R8-18", "S8-1")),
    _E("E8-07", "Example 1 movement 1 critical gap not reproducible",
       "Table 8.13 prints tc = 3.48 s; 2.70 + 0.457 ln(4.99) = 3.435 s (3.439 s with Table 8.7's 0.46).",
       (ch8("Table 8.13", 16, section="8.6.1"),), "inconsistency",
       "Marked erratum in Step D; capacity is checked from the printed tc (gives the printed 334).",
       ("Eq 8.13",)),
    _E("E8-08", "Example 1 movement 7 critical gap not reproducible",
       "Table 8.13 prints tc = 5.19 s; 3.80 + 0.885 ln(4.94) = 5.214 s.",
       (ch8("Table 8.13", 16, section="8.6.1"),), "inconsistency",
       "Marked erratum in Step D; capacity is checked from the printed tc (gives the printed 38).",
       ("Eq 8.13",)),
    _E("E8-09", "Example 2 Table 8.16 label '22x2.34'",
       "Row 1 heavy vehicles is labelled '22x2.34 =47'; the count in Table 8.15 is 20 and 20 x 2.34 = 46.8 = 47.",
       (ch8("Table 8.16", 18, section="8.6.2"),), "printing",
       "None needed; the product printed is correct for the count."),
    _E("E8-10", "Example 2 Table 8.17 prints two-lane formulas for Vc8 and Vc11",
       "Table 8.17 prints v4+v5+v1+v2+v3+v10 and v1+v2+v4+v5+v6+v7 (Eq 8.11, 8.12) for a four-lane divided "
       "intersection, but the printed values 3326 and 3330 equal Eq 8.9 and 8.10 (without v3, v6).",
       (ch8("Table 8.17", 18, section="8.6.2"),), "printing",
       "Step D tests the printed values against Eq 8.9/8.10.", ("R8-13", "R8-14")),
    _E("E8-11", "Example 2 movement 4 critical gap does not follow Eq 8.13",
       "Table 8.18 prints tc = 3.15 s; 2.7 + 0.457 ln(14.32) = 3.916 s. With Eq 8.13 the capacity is about 701 PCU/h "
       "instead of 1075, and v/c = 396/701 = 0.565 (LOS D) instead of 0.37 (LOS C).",
       (ch8("Table 8.18", 19, section="8.6.2"), ch8("Table 8.19", 19, section="8.6.2")), "inconsistency",
       "Approved: the engine follows Eq 8.13. Step D checks Eq 8.14 reproduces 1075 from the printed tc, and asserts "
       "LOS D end to end under @pytest.mark.erratum.", ("Eq 8.13",)),
    _E("E8-12", "Example 2 movements 7 and 10 critical gaps do not follow Eq 8.13",
       "Table 8.18 prints tc = 5.22 s and 5.19 s; 3.8 + 0.885 ln(16.38) = 6.275 s and 3.8 + 0.885 ln(15.70) = 6.237 s. "
       "With Eq 8.13 the capacities are about 162 and 160 PCU/h instead of 344 and 343, so v/c > 1 (LOS F). "
       "The manual prints no LOS for these movements.",
       (ch8("Table 8.18", 19, section="8.6.2"), ch8("Table 8.19", 19, section="8.6.2")), "inconsistency",
       "Approved: the engine follows Eq 8.13. Step D checks Eq 8.14 reproduces 344 and 343 from the printed tc, and "
       "asserts LOS F end to end under @pytest.mark.erratum.", ("Eq 8.13",)),
    _E("E8-13", "Example 2 PLV for movements 8 and 11 not reproducible",
       "Table 8.18 prints PLV 17.25 and 24.81; recomputed from Table 8.15 over the streams of Eq 8.9/8.10: 16.20 and "
       "16.24 (17.08 and 15.90 if v3/v6 are included). No basis tried reproduces them. tc and capacity are consistent "
       "with the printed PLV.",
       (ch8("Table 8.18", 19, section="8.6.2"),), "inconsistency",
       "Marked erratum in Step D; tc is tested from the printed PLV.", ("Eq 8.13",)),
    _E("E8-14", "Capacity equation renumbered 'Equation 8.15' in Example 2",
       "Example 2 Step 5 prints the capacity equation as 'Equation 8.15'; it is Eq 8.14. There is no Eq 8.15 in the "
       "method.",
       (ch8("Section 8.6.2, Step 5", 19, section="8.6.2"),), "printing",
       "None needed; the software cites Eq 8.14.", ("Eq 8.14",)),
    _E("E8-15", "Annexure 8B equation numbered 8C.1; subscripts differ from the legend",
       "The PCU equation in Annexure 8B is numbered 'Equation 8C.1' (Annexure 8C is the gap worksheet). The equation "
       "image uses OTcs and Wcs; the legend defines OTsc and wsc (standard car).",
       (ch8("Equation 8C.1", 24, section="Annexure 8B"),), "printing",
       "Cited as 'Eq 8C.1 (Annexure 8B)'; the standard-car meaning from the legend is used.", ("Eq 8C.1", "R8-25")),
    _E("E8-16", "Base condition 'divided' vs two-lane undivided tables",
       "Section 8.3 lists '2 or 4 lane divided major road' as a base condition, but Tables 8.6-8.8 give values for "
       "'Four lane divided' and 'Two lane undivided' intersections.",
       (ch8("Section 8.3", 4, section="8.3"), ch8("Table 8.6", 12, section="8.5.4")), "conflict",
       "Only the two configurations the tables cover are offered (four-lane divided, two-lane undivided); any other "
       "configuration is an input error.", ("R8-28c", "R8-17", "R8-19", "R8-22")),
    _E("E8-17", "Gaps between LOS bands in Table 8.9",
       "Bands are printed < 0.15, 0.16-0.35, 0.36-0.55, 0.56-0.80, 0.81-1.00, > 1.00; v/c values in "
       "0.15-0.16, 0.35-0.36, 0.55-0.56 and 0.80-0.81 fall in no band.",
       (ch8("Table 8.9", 13, section="8.5.6"),), "ambiguity",
       "S8-12 (approved): worse LOS, disclosed.", ("R8-23", "S8-12")),
    _E("E8-18", "Printed follow-up times are rounded",
       "Tables 8.14 and 8.19 print tf to two decimals; Example 2 movement 1 with the printed tf 2.39 gives 708.2, "
       "with tf = 0.6 x 3.99 = 2.394 gives 707.4 (printed 707).",
       (ch8("Table 8.19", 19, section="8.6.2"),), "printing",
       "Engine and tests use tf = 0.6 tc unrounded.", ("R8-20",)),
    _E("E8-19", "Example 1 Table 8.13 header uses ln(PHV)",
       "The header of Table 8.13 writes the critical gap as tc,base + fLV x ln(PHV) and 'Proportion of heavy "
       "vehicles'; Eq 8.13 uses ln(PLV), large vehicles.",
       (ch8("Table 8.13", 16, section="8.6.1"),), "printing", "None needed.", ("Eq 8.13",)),
    _E("E8-20", "Tractors: one class in Table 8.1, two PCU values in Table 8.3",
       "Table 8.1 lists 'Tractors / Tractor with Trailers' (TRAC) as one class; Table 8.3 gives Tractors 1.62 and "
       "Tractors with Trailer 3.13.",
       (ch8("Table 8.1", 6, section="8.5.1"), ch8("Table 8.3", 8, section="8.5.2")), "inconsistency",
       "Tractor and tractor with trailer are separate inputs, each with its Table 8.3 PCU.", ("R8-01", "R8-03")),
    _E("E8-21", "No adjustment factors for non-base intersections",
       "Section 8.3 says non-base intersections need adjustment factors 'for deviations from the base conditions'; "
       "the chapter gives none.",
       (ch8("Section 8.3", 4, section="8.3"),), "omission",
       "S8-7 (approved): compute, with a prominent warning listing the failed conditions. No factor is invented.",
       ("R8-28h", "S8-7")),
    _E("E8-22", "Blank two-lane cells in Tables 8.6 and 8.7",
       "Two-lane undivided rows have no values for LCV, Bus and TAT/MAT, and none for Big Car in the minor-street "
       "rows ('-' indicates insufficient sample size).",
       (ch8("Table 8.6", 12, section="8.5.4"), ch8("Table 8.7", 12, section="8.5.4")), "omission",
       "S8-6 (approved): error if the chosen vehicle column is blank; never filled from another cell. With the default "
       "Standard Car column (S8-3) every cell exists.", ("R8-17", "R8-19", "S8-6")),
    _E("E8-23", "Lane-specific conflicting flow not quantified",
       "The text says a multilane movement conflicts only with traffic on 'this particular lane' (rank 2) or the "
       "'lane next to the median' (rank 3), but no lane distribution method is given; Eq 8.1-8.12 use whole "
       "movement flows.",
       (ch8("Section 8.5.3", 9, section="8.5.3"), ch8("Section 8.5.3", 10, section="8.5.3")), "omission",
       "S8-13 (approved): not applied; disclosure note in the trace.", ("R8-27d", "R8-27e", "S8-13")),
    # ---- found in the Step A recheck ------------------------------------------------------------
    _E("E8-24", "Table 8.6 note refers to Annexure 8C for site-specific critical gaps",
       "The note under Table 8.6 says the method for site-specific critical gaps is 'presented in Annexure 8C'. "
       "Annexure 8C is the gap and lag recording worksheet; the critical gap method (Occupancy Time Method) is "
       "Annexure 8A, as Section 8.5 says.",
       (ch8("Table 8.6, note", 12, section="8.5.4"), ch8("Section 8.5", 5, section="8.5")), "printing",
       "Site-specific tc override is labelled as Annexure 8A (data recorded as in Annexure 8C).", ("R8-17", "R8-24"),
       found_in="step-A recheck"),
    _E("E8-25", "Eq 8.13 legend: symbols missing and 'x' means vehicle type",
       "The printed legend of Eq 8.13 has the symbols missing ('Where, is the critical gap (s) for vehicle type x, is "
       "the base critical gap ...'). It defines x as a vehicle type, while Eq 8.14 uses x for the movement and "
       "defines tc,x as the 'critical gap of standard passenger cars for movement x'.",
       (ch8("Equation 8.13 legend", 12, section="8.5.4"), ch8("Equation 8.14 legend", 13, section="8.5.5")),
       "printing",
       "Symbols restored from the equation itself; S8-3 (approved) uses the Standard Car column for the movement.",
       ("Eq 8.13", "Eq 8.14", "S8-3"), found_in="step-A recheck"),
    _E("E8-26", "Which equations change when the major left turn is not channelized",
       "p. 8-9: for four-lane divided major streets the left turn 'is to be added' to Eq 8.1/8.2 if it is not "
       "channelized or flared, without saying which movement (Figure 8.9 shows movement 6 against movement 1 and "
       "movement 3 against movement 4). p. 8-11: Eq 8.11/8.12 (with v3, v6) apply 'for two-lane major street "
       "configuration or when left turn traffic emerging from major street is not channelized'. p. 8-9/8-10: on a "
       "two-lane undivided major street the left turn 'is not channelized'. No rule is given for rank 3 (Eq 8.5-8.8). "
       "So the channelization input affects the four-lane equations, not the two-lane ones.",
       (ch8("Section 8.5.3", 9, section="8.5.3"), ch8("Section 8.5.3", 11, section="8.5.3")), "ambiguity",
       "Needs confirmation of S8-8 before Step B (the approved S8-8 wording applied it to the two-lane equations).",
       ("R8-05", "R8-06", "R8-13", "R8-14", "R8-27a", "R8-27b", "R8-27c", "S8-8"), found_in="step-A recheck"),
    # ---- found in the Step D worked-example validation --------------------------------------------
    _E("E8-27", "The two worked examples count the conflicting streams of PLV differently",
       "For movement 7 at a four-lane divided intersection (Eq 8.5: v4 + v5 + v1 + 0.5v2), Example 8.6.1 prints "
       "PLV = 4.94, which equals the unweighted share over movements 4, 5, 1 and 2 (4.938; weighted 5.12). "
       "Example 8.6.2 prints PLV = 16.38 and 15.70 for movements 7 and 10, which match the share weighted by the "
       "0.5 coefficients (16.33, 15.65; unweighted 15.89 for both), with the same small upward offset as its "
       "movements 1 and 4.",
       (ch8("Table 8.13", 16, section="8.6.1"), ch8("Table 8.18", 19, section="8.6.2")), "inconsistency",
       "Decision D8-2: S8-9 default is 'weighted' (consistent with Eq 8.5/8.6 and Example 8.6.2); 'unweighted' "
       "is kept as an option and reproduces Example 8.6.1.", ("Eq 8.13", "S8-9"), found_in="step-D validation"),
    _E("E8-28", "Example 1 LCV and heavy-vehicle PCU cells use about 2.36",
       "In Table 8.11 the 'All Heavy Vehicles' cells for movements 2, 5, 6, 7 (172, 253, 156, 168) equal count x "
       "2.36, not the 2.34 written in row 1; the LCV cells for movements 2, 5, 6, 7, 9 (196, 238, 219, 142, 21) "
       "are count x about 2.36 instead of x 1.70. The printed totals do not equal the sums of the printed cells "
       "either (movement 2 cells sum to 3292, printed v2 = 3227).",
       (ch8("Table 8.11", 15, section="8.6.1"),), "inconsistency",
       "Validation starts later stages from the printed totals; each cell is checked and marked.", ("R8-03",),
       found_in="step-D validation"),
)


def by_id() -> dict[str, Erratum]:
    out: dict[str, Erratum] = {}
    for e in CH8_ERRATA:
        if e.id in out:
            raise ValueError(f"duplicate erratum id {e.id}")
        out[e.id] = e
    return out
