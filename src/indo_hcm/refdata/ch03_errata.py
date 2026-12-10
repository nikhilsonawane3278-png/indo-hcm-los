"""Chapter 3 errata register (E3-nn): manual printing errors, inconsistencies and gaps found while
building and validating Chapter 3. The data in ch03_multilane.py is never corrected silently."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.errata_base import Erratum


def _l(item, page, section=None):
    return ref(3, item, page, section)


CH3_ERRATA = (
    Erratum("E3-01", "Eq 3.13 adds +74 PCU/h for a median of 2.50 m or more, which is the base condition",
            "Section 3.3 lists a median of at least 2.5 m as a base condition, yet Eq 3.13 adds 74 PCU/h to the "
            "base capacity C for exactly that case, and Eq 3.14 (median < 2.50 m) adds nothing. Read literally, "
            "the base capacity of Eq 3.9 corresponds to a narrow median.",
            (_l("Equation 3.13", 15, "3.9.2"), _l("Section 3.3", 5, "3.3")), "inconsistency",
            "Applied as printed: four-lane median >= 2.50 m uses Eq 3.13 (+74), < 2.50 m uses Eq 3.14. Disclosed on "
            "the step.", ("R3-15", "R3-16")),
    Erratum("E3-02", "Roughness term: 'no adjustment for IRI <= 2.7' but the equation subtracts the full IRI",
            "The legend of Eq 3.11/3.12 says no adjustment is required for IRI <= 2.7 m/km, but the equation "
            "subtracts the full IRI (Example 3.12.1 subtracts 4.7 x 3.6). It is not stated whether IRI or the excess "
            "over 2.7 should be used above the threshold.", (_l("Equation 3.11 legend", 15, "3.9.1"),
                                                             _l("Section 3.12.1", 19, "3.12.1")),
            "ambiguity", "Setting S3-3: default 'full IRI above 2.7, no term at or below 2.7' (as Example 3.12.1); "
                         "option 'excess over 2.7'.", ("R3-12", "R3-13", "R3-14", "S3-3")),
    Erratum("E3-03", "N in the Se equations: 'volume in the period of analysis T' but the examples use veh/h",
            "Sec. 3.5.4 defines N as the traffic volume in the analysis period T (5 minutes), while all four "
            "examples use the hourly volume (e.g. 64.7 x 1/1450).", (_l("Equation 3.6 legend", 8, "3.5.4"),
                                                                    _l("Section 3.12.2", 22, "3.12.2")),
            "definition", "N is the hourly directional volume (veh/h), as in every worked example. Disclosed.",
            ("R3-05", "R3-06")),
    Erratum("E3-04", "Example 3.12.2 gives SMS 63 km/h but computes density with 60 km/h",
            "The input list states a space mean speed of 63 km/h; Step 4.1.2 divides by 60 (3800/60 = 63).",
            (_l("Section 3.12.2", 22, "3.12.2"),), "inconsistency",
            "The stated input (63 km/h) is used; the test records the printed density and the LOS (C either way).",
            ("R3-25",), "step-D validation"),
    Erratum("E3-05", "Example 3.12.4 cites Table 3.7 (pictorial) for the density LOS",
            "Table 3.7 is the pictorial illustration; the four-lane density thresholds are in Table 3.8.",
            (_l("Section 3.12.4", 25, "3.12.4"),), "printing", "Table 3.8 / 3.9 used.", ("R3-20",)),
    Erratum("E3-06", "Example 3.12.3 'number of lanes = demand / service volume' is not explained",
            "The example divides the directional design volume by the LOS B service volume of a whole carriageway "
            "and concludes 'four lanes' from a ratio of 1.88 although the demand (2563) exceeds the LOS B service "
            "volume (1362). The rule behind the ratio is not given.", (_l("Section 3.12.3", 24, "3.12.3"),),
            "ambiguity", "The planning result reports demand, service volume for the target LOS, the ratio as "
                         "printed, v/c and the v/c LOS. It does not infer a lane count from the ratio.", ()),
    Erratum("E3-07", "Gaps between LOS bands in Tables 3.8 and 3.9",
            "Density bands are printed as integers (A <= 18, B 19-27 ...) and v/c bands to two decimals "
            "(0.20/0.21, ...), so values such as 18.5 PCU/km or 0.205 fall between bands.",
            (_l("Table 3.8", 17, "3.10"), _l("Table 3.9", 17, "3.10")), "ambiguity",
            "Setting S3-5: a value in a gap takes the worse LOS (default) or the better LOS.",
            ("R3-20", "R3-21", "R3-22", "R3-23", "S3-5")),
    Erratum("E3-08", "Eq 3.6 has a TT term but Eq 3.7/3.8 do not; how to add a significant TT share is not given",
            "The text says TT below about 2 % can be ignored and a significant share 'may be considered by "
            "utilizing their PCU factors', but not how to combine a PCU flow with Se.",
            (_l("Section 3.7", 13, "3.7"),), "omission",
            "Decision D3-2: below 2 % TT stay in N and the proportions (no TT coefficient); at 2 % or more Se is "
            "applied to the stream without TT and TT is added with its Table 3.4 median PCU. Warning shown.",
            ("R3-05", "R3-06", "R3-07")),
    Erratum("E3-09", "Operating speed headway: 8 s in the text, 10 s in Annexure 3A",
            "Sec. 3.2/3.5.3 define low-volume conditions by headways of 8 s or more; Annexure 3A says 10 s.",
            (_l("Section 3.5.3", 7, "3.5.3"), _l("Annexure 3A", 28, "3A.1")), "conflict",
            "Information only (operating speed is a user input); the input help quotes both.", ()),
    Erratum("E3-10", "Example 3.12.1 prints Eq 3.11 without VOSbase and describes PSW reversed",
            "Step 2 prints 'VOSadj = 4.7 x IRI - 0.6 x GR - 0.03 x CU' (VOSbase missing) but computes 100 - ...; "
            "Step 3 calls PSW 'base width - actual width' but computes 0.5 - 1.5 = -1 (actual - base), and cites "
            "Eq 3.14 as 'Median Width <= 2.50 m' (Eq 3.14 says < 2.50 m).", (_l("Section 3.12.1", 19, "3.12.1"),
                                                                           _l("Section 3.12.1", 20, "3.12.1")),
            "printing", "Eq 3.11 and the PSW legend of p. 3-15 are followed.", ("R3-12", "R3-16", "R3-18")),
    Erratum("E3-11", "Example PCU factors differ from the Table 3.4 medians",
            "Method 2 of Example 3.12.1 uses BC 1.5, TW 0.3, AUTO 1.3 (four-lane medians 1.45, 0.40, 1.20); "
            "Example 3.12.2 uses TW 0.3 (six-lane median 0.35). The values are inside the printed ranges.",
            (_l("Section 3.12.1", 20, "3.12.1"), _l("Section 3.12.2", 22, "3.12.2")), "inconsistency",
            "Medians are used by default (S3-2). The examples' factors are entered as site PCUs in the validation "
            "test only.", ("R3-03a", "R3-03b"), "step-D validation"),
    Erratum("E3-12", "Mini bus is a vehicle type in Table 3.3 but has no PCU or Se coefficient",
            "Table 3.3 lists Mini Bus (MB); Table 3.4 and Eq 3.7/3.8 do not.", (_l("Table 3.3", 11, "3.6"),
                                                                              _l("Table 3.4", 12, "3.6")),
            "omission", "MB is not offered as a class; a mini bus count needs a site PCU (as 'other' with a site "
                        "value) or must be entered under another class by the analyst, who is told so.", ()),
    Erratum("E3-13", "Se equations are said to be in Section 3.5.4 / 3.6.2",
            "Sec. 3.5.4 refers to Eq 3.7/3.8 'in Section 3.6.2' and Sec. 3.7 to 'Section 3.5.4'; they are in "
            "Section 3.7.", (_l("Section 3.5.4", 8, "3.5.4"), _l("Section 3.7", 13, "3.7")), "printing",
            "None needed.", ("R3-05", "R3-06")),
    Erratum("E3-14", "Examples evaluate Se with proportions rounded to whole percent",
            "Examples 3.12.1 and 3.12.2 substitute the composition rounded to whole percent (e.g. p_BC = 0.20 for "
            "256/1250 = 0.2048) and round Se to two decimals before multiplying (Ex 3.12.1: Se 1.64, Q 2050; "
            "unrounded Se 1.6325, Q 2041).", (_l("Section 3.12.1", 20, "3.12.1"), _l("Section 3.12.2", 22, "3.12.2")),
            "inconsistency", "Proportions and Se are carried unrounded; the validation test compares with the printed "
                             "values at the tolerance this rounding explains and checks the LOS.",
            ("R3-05", "R3-06"), "step-D validation"),
    Erratum("E3-15", "Example 3.12.1 Method 2 density printed as 50 for 1978/40 = 49.45",
            "Step 4.2.2 prints K = 1978 / 40 = 50 PCU/km/dir.; the quotient is 49.45 (49 when rounded).",
            (_l("Section 3.12.1", 21, "3.12.1"),), "printing", "Unrounded density used; LOS D either way.",
            ("R3-25",), "step-D validation"),
)


def by_id() -> dict[str, Erratum]:
    out = {e.id: e for e in CH3_ERRATA}
    if len(out) != len(CH3_ERRATA):
        raise ValueError("duplicate Chapter 3 erratum id")
    return out
