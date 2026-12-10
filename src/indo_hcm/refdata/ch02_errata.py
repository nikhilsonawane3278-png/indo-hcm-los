"""Chapter 2 errata register (E2-nn). The data in ch02_two_lane.py is never corrected silently."""

from __future__ import annotations

from indo_hcm.core.sources import SourceRef, ref
from indo_hcm.refdata.errata_base import Erratum


def _l(item, page, section=None):
    return ref(2, item, page, section)


CH2_ERRATA = (
    Erratum("E2-01", "Eq 2.8 printed as Q = K + V",
            "The flow-density-speed identity is printed with '+'; it is a product (Q = K x V). Not used by the "
            "software (no field speed-flow fitting).", (_l("Equation 2.8", 14, "2.9.1"),), "printing",
            "Not used.", ()),
    Erratum("E2-02", "Follower equation: Eq 2.22 duplicates Eq 2.21 and Eq 2.23 prints the critical-gap formula",
            "Sec. 2.11.2 prints Eq 2.22 identical to Eq 2.21, and under 'Equation 2.23' prints CG = 74.8 Q^-0.45 "
            "while defining NF and Q in PCU/h. The NF relation NF = 1.1742 Q^0.9306 is printed only as Executive "
            "Summary Equation 5 (p. xi); Example 2.12.2 uses 'NF = 1.1742*...' and its results (580, 661) follow it.",
            (_l("Equation 2.22", 22, "2.11.2"), _l("Equation 2.23", 23, "2.11.2"),
             SourceRef(chapter=2, item="Executive Summary Equation 5", manual_page="xi", pdf_page=11)),
            "printing", "NF = 1.1742 Q^0.9306 (Executive Summary Eq 5) is used, with Q the two-way flow in PCU/h; "
                        "both example values reproduce.", ("R2-27", "R2-28")),
    Erratum("E2-03", "How fw, fps and fds combine with base capacity is not written",
            "Sec. 2.10 gives the factors 'to be applied on the base capacity' but no equation; the roughness (Eq "
            "2.17-2.20) and hill (Eq 2.13/2.14) relations give capacity directly.",
            (_l("Section 2.10", 16, "2.10"),), "omission",
            "Adjusted capacity = base capacity x fw x fps x fds (S2-3). Roughness and hill capacities replace the "
            "base capacity; fps is not applied to Eq 2.17/2.18 (they already separate paved shoulders) (D2-3).",
            ("R2-26", "S2-3")),
    Erratum("E2-04", "Factors between and beyond the tabulated widths, shoulders and splits",
            "Tables 2.6-2.8 give point values; the text calls the split effect linear but states no rule for "
            "intermediate widths or shoulders, nor for values outside the tables.",
            (_l("Table 2.6", 17, "2.10.1"), _l("Table 2.7", 17, "2.10.2"), _l("Table 2.8", 17, "2.10.3")),
            "omission", "Linear interpolation between tabulated points (S2-4); values outside the table stop the "
                        "calculation (no extrapolation).", ("R2-21", "R2-22", "R2-23", "R2-24", "R2-25", "S2-4")),
    Erratum("E2-05", "Direction of PCU change with composition stated both ways",
            "p. 2-11 says the higher PCU 'corresponds to a percent' (true for two-wheelers) and then that 'PCU value "
            "for vehicle types increases with increase in their proportion'. Example 2.12.1 decreases the "
            "two-wheeler PCU and increases all others.", (_l("Section 2.7", 11, "2.7"),
                                                          _l("Example 2.12.1", 25, "2.12.1")),
            "conflict", "As Example 2.12.1: two-wheelers decrease from the upper to the lower PCU over a-b; other "
                        "types increase.", ("R2-05",)),
    Erratum("E2-06", "Composition outside the Table 2.5 range",
            "The rule 'interpolation cannot be used and the limiting value of PCU range is to be taken' appears only "
            "in the note to Example 2.12.1.", (_l("Example 2.12.1", 25, "2.12.1"),), "omission",
            "The limiting value is taken (lower PCU below a, upper above b; reversed for two-wheelers), with a note.",
            ("R2-05",)),
    Erratum("E2-07", "Gaps and a shared edge in Tables 2.9 and 2.10",
            "NFPC: A <= 0.15 and B 0.15-0.25 share 0.15; gaps at 0.25/0.26, 0.40/0.41, 0.55/0.56, 0.70/0.71. v/c "
            "bands have two-decimal gaps (0.25/0.26 etc.).", (_l("Table 2.9", 23, "2.11"), _l("Table 2.10", 23, "2.11")),
            "ambiguity", "Setting S2-6: worse LOS (default) or better LOS.",
            ("R2-29", "R2-30", "R2-31", "R2-33", "S2-6")),
    Erratum("E2-08", "Capacity in NFPC: base or adjusted not stated",
            "NFPC is 'number of followers as percent of capacity'; Example 2.12.2 divides by the base capacity (on a "
            "base section, where both are equal).", (_l("Section 2.11", 21, "2.11"),), "ambiguity",
            "Setting S2-5: adjusted capacity (default, the prevailing capacity) or base capacity.", ("S2-5",)),
    Erratum("E2-09", "Example 2.12.2: base capacity 2946 without its operating speed; table references",
            "2946 PCU/h equals Eq 2.10 at VOS = 75.06 km/h, which is not given; the LOS is read from 'Table 2.8' "
            "(Table 2.9), and data from 'Section 2.10.1' (Example 2.12.1).", (_l("Example 2.12.2", 26, "2.12.2"),),
            "omission", "The preset enters 2946 PCU/h as a given base capacity.", ()),
    Erratum("E2-10", "Example 2.12.2 Table 2.13: MAT printed 59",
            "17 x 5.22 = 88.7; the total 785 is consistent with 89, so the MAT cell is a misprint.",
            (_l("Table 2.13", 26, "2.12.2"),), "printing", "Software 785 total reproduces (MAT 88.7).", ()),
    Erratum("E2-11", "Example 2.12.1 ranges and table references",
            "Step 2 lists the big-car range as 1.1-2.5 but the calculation uses 1.13 (Table 2.4); the problem cites "
            "'Tables 2.3 and 2.4' for Tables 2.4 and 2.5 and 'Table 2.10' for Table 2.11. Compositions are rounded "
            "to one decimal (6.3 for 6.25 %).", (_l("Example 2.12.1", 23, "2.12.1"), _l("Example 2.12.1", 24, "2.12.1")),
            "printing", "Table 2.4 values and exact shares are used; Table 2.12 PCUs reproduce to two decimals.", ()),
    Erratum("E2-12", "Hill example cites Eq 2.14/2.15; capacities 1-2 PCU/h off",
            "Example 2.12.3 cites 'Equation 2.14' for the speed model (Eq 2.13) and 'Equation 2.15' for capacity (Eq "
            "2.14). Table 2.16 capacities are 1-2 PCU/h below Eq 2.14 with the printed speeds (e.g. 23.6 x 60.5 + "
            "167 = 1594.8, printed 1593).", (_l("Example 2.12.3", 26, "2.12.3"), _l("Table 2.16", 27, "2.12.3")),
            "printing", "Eq 2.13 and 2.14 are applied as printed; tests allow the printed rounding.", ("R2-12",)),
    Erratum("E2-13", "Se models omit some types",
            "Eq 2.6 (single lane) has no multi-axle-truck term; neither model includes NMT (Sec. 2.8 says to add "
            "them with Table 2.4 PCUs).", (_l("Equation 2.6", 13, "2.8"), _l("Section 2.8", 14, "2.8")), "omission",
            "With Se, NMT (and MAT on single-lane roads) are excluded from N and the proportions and added with the "
            "Table 2.4 median PCU, with a warning for MAT (D2-2).", ("R2-06", "R2-07")),
    Erratum("E2-14", "Mini bus has no PCU",
            "Table 2.2 lists mini buses (MB) but Table 2.4 gives no PCU for them.", (_l("Table 2.2", 6, "2.6"),
                                                                                    _l("Table 2.4", 11, "2.7")),
            "omission", "Mini buses are not an input class; a site PCU must be used by entering them under another "
                        "class or as PCU flow.", ("R2-03",)),
)


def by_id() -> dict[str, Erratum]:
    out = {e.id: e for e in CH2_ERRATA}
    if len(out) != len(CH2_ERRATA):
        raise ValueError("duplicate Chapter 2 erratum id")
    return out
