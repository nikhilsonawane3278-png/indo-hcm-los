"""Chapter 10 errata register (E10-nn). The data in ch10_reliability.py is never corrected silently."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.errata_base import Erratum


def _l(item, page, section=None):
    return ref(10, item, page, section)


CH10_ERRATA = (
    Erratum("E10-01", "Planning time defined two ways",
            "Sec. 10.3 makes planning time the 95th percentile travel time (BT = PT - average); Example 10.17.2 "
            "computes PT as T90 - T10. Table 10.2 values fit T95 (PT ≈ Table 10.1 time + BT); Tables 10.5-10.7 print "
            "PT/km below the average time/km, which only a spread (T90 - T10) can give.",
            (_l("Section 10.3", 3, "10.3"), _l("Example 10.17.2", 16, "10.17.2"), _l("Table 10.7", 15, "10.16")),
            "conflict", "Setting S10-1: by table (default: T95 for Table 10.2, T90 - T10 for Tables 10.5-10.7), T95 "
                        "everywhere, or T90 - T10 everywhere (reproduces Example 10.17.2).",
            ("R10-06a", "R10-12", "S10-1")),
    Erratum("E10-02", "Example 10.17.2 PTI mixes per-km and per-segment times",
            "PTI is printed as the per-km T95 divided by the 2-km free-flow time 2.4 min (4.49/2.4 = 1.87); Eq 10.5 "
            "on one basis gives 8.99/2.4 = 3.75.", (_l("Example 10.17.2", 16, "10.17.2"),), "inconsistency",
            "Setting S10-2: Eq 10.5 on one basis (default) or the example's ratio.", ("R10-04", "S10-2")),
    Erratum("E10-03", "CV in percent (Eq 10.3) but tables use a ratio",
            "Eq 10.3 multiplies by 100 %; Tables 10.4-10.7 print CV as 0.09, 0.15 ...",
            (_l("Equation 10.3", 3, "10.3"), _l("Table 10.4", 13, "10.13")), "inconsistency",
            "CV computed as a ratio to match the tables.", ("R10-02",)),
    Erratum("E10-04", "'BTI/km' and 'PTI/km' headings",
            "Tables 10.5-10.7 head the indices 'per km', but indices are ratios; Tables 10.5/10.6 print BTI as a "
            "percentage (15, 28 ...) while Table 10.3 prints a ratio (0.10, 0.50 ...).",
            (_l("Table 10.5", 14, "10.14"),), "definition",
            "Indices are length-independent ratios; BTI is compared x 100 for Tables 10.5/10.6.", ()),
    Erratum("E10-05", "Table 10.6 PT/km gap 1.0-1.5", "B is '> 0.6 - 1.0' and C '> 1.5 - 1.8'.",
            (_l("Table 10.6", 14, "10.15"),), "printing", "Values in the gap take B: C is printed '> 1.5', and printed signs are never overridden.",
            ("R10-10c",)),
    Erratum("E10-06", "Table 10.3 interrupted BTI: C starts at 0.31 while B ends at 0.50",
            "Overlap 0.31-0.50.", (_l("Table 10.3", 11, "10.11.2"),), "printing", "Overlap handled by S10-6.",
            ("R10-07e",)),
    Erratum("E10-07", "Table 10.7 title and text disagree; Sec. 10.15 cites Tables 10.7 and 10.8",
            "Table 10.7 says uninterrupted four-lane road; Sec. 10.16 describes an interrupted 4-lane corridor with "
            "three intersections. Sec. 10.15 refers to 'Tables 10.7 and 10.8' for two-wheelers (Table 10.6; there is "
            "no Table 10.8).", (_l("Table 10.7", 15, "10.16"), _l("Section 10.15", 14, "10.15")), "inconsistency",
            "Table 10.7 offered for cars on four-lane divided urban roads; the title conflict is shown.", ()),
    Erratum("E10-08", "Unsigned shared edges in Tables 10.1, 10.2 and 10.7",
            "Rows such as '64 - 80' and '80 - 95' share their edges.", (_l("Table 10.1", 9, "10.10"),), "ambiguity",
            "Setting S10-6: worse LOS (default) or better LOS.", ("S10-6",)),
    Erratum("E10-09", "Percentile and standard-deviation conventions not stated",
            "Example 10.17.2 percentiles match linear interpolation between order statistics (position (n-1)p); "
            "the SD convention is not stated.", (_l("Example 10.17.2", 16, "10.17.2"),), "omission",
            "Setting S10-4 (linear interpolation, reproduces the example) and S10-3 (sample SD, n - 1).",
            ("S10-3", "S10-4")),
    Erratum("E10-10", "How several measures combine into one LOS",
            "Each table gives several measures; Example 10.17.2 reports one LOS 'based on PT and PTI' without a rule.",
            (_l("Example 10.17.2", 16, "10.17.2"),), "omission",
            "Setting S10-5: worse LOS of the recommended measures (PT and PTI for private vehicles; all measures of "
            "Tables 10.1, 10.4-10.7), or of all measures.", ("R10-13", "S10-5")),
)


def by_id() -> dict[str, Erratum]:
    out = {e.id: e for e in CH10_ERRATA}
    if len(out) != len(CH10_ERRATA):
        raise ValueError("duplicate Chapter 10 erratum id")
    return out
