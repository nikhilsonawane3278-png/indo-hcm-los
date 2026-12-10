"""Chapter 7 errata register (E7-nn). The data in ch07_roundabouts.py is never corrected silently."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.errata_base import Erratum


def _l(item, page, section=None):
    return ref(7, item, page, section)


CH7_ERRATA = (
    Erratum("E7-01", "Critical gap and follow-up time differ between Tables 7.5 and 7.6",
            "Table 7.5 gives Tc/Tf 2.00/1.50, 1.90/1.40, 1.65/1.25, 1.60/1.20; Table 7.6 uses 2.01/1.51, 1.87/1.40, "
            "1.65/1.24, 1.61/1.21. Tf/Tc in Table 7.5 is 0.75, 0.74, 0.76 and 0.75 against the stated 0.75.",
            (_l("Table 7.5", 11, "7.5.3"), _l("Table 7.6", 12, "7.6")), "conflict",
            "Setting S7-1: the Table 7.6 models as printed (default, used by the examples), Eq 7.1-7.3 with the "
            "Table 7.6 Tc/Tf unrounded, Eq 7.1-7.3 with Table 7.5, or field Tc (Tf = 0.75 Tc).",
            ("R7-05", "R7-06", "S7-1")),
    Erratum("E7-02", "Example capacities use different A and B from Table 7.6",
            "Example 7.8.1 Table 7.11 matches the printed Table 7.6 model (C1 2426) but Table 7.12 uses 2431, 1872, "
            "2682, 2093. Example 7.8.2 Table 7.16 (2350, 1793, 2602, 2013) was computed with Example 7.8.1's "
            "circulating flows; Table 7.17 (2543, 2144, 2733, 2258) follows Eq 7.1-7.3 with the Table 7.6 Tc/Tf "
            "unrounded.", (_l("Table 7.11", 16, "7.8.1"), _l("Table 7.12", 16, "7.8.1"),
                           _l("Table 7.16", 19, "7.8.2"), _l("Table 7.17", 19, "7.8.2")),
            "inconsistency", "Both example capacities are tested against S7-1 'table_7_6' and 'eq_from_table_7_6'; "
                             "the roundabout LOS is unaffected (it comes from delay).", ("R7-06",)),
    Erratum("E7-03", "Gaps in Table 7.7",
            "A '< 5', B '6 <= d < 15', C '16 <= d < 20' ... leave 5-6, 15-16, 20-21, 35-36 s and exactly 65 s "
            "uncovered; Example 7.8.2 reads 18.67 s as 'in the range of 15-20 seconds'.",
            (_l("Table 7.7", 13, "7.7"), _l("Example 7.8.2", 19, "7.8.2")), "ambiguity",
            "Setting S7-3: worse LOS (default) or better LOS; a band printed with a strict sign ('< 5') never takes a "
            "value beyond it, so a 5-6 s delay is B under either setting.", ("R7-11", "S7-3")),
    Erratum("E7-04", "Delay model input: veh/h in Eq 7.4, 'PCU/h' in Example 7.8.2",
            "Eq 7.4 defines x as total approach flow in veh/h; Example 7.8.2 says 'total approach volume as 3150 "
            "PCU/h' but 3150 is the veh/h total of Table 7.13.", (_l("Equation 7.4", 13, "7.7"),
                                                                    _l("Example 7.8.2", 19, "7.8.2")),
            "printing", "x = total entry flow in veh/h, as Eq 7.4.", ("R7-10",)),
    Erratum("E7-05", "'v/c ratio of a lane' with entry capacity per approach",
            "The F rule refers to the v/c of a lane, but capacity is computed per entry (two-lane approach); the "
            "examples do not check it.", (_l("Section 7.7", 13, "7.7"),), "ambiguity",
            "Entry v/c = Qe / C per arm (PCU/h); any entry above 1.0 gives LOS F (D7-4).", ("R7-12",)),
    Erratum("E7-06", "Example PCU values and arithmetic",
            "Example 7.8.2 Table 7.14 prints LCV 1.5 (Table 7.4: 1.53); Example 7.8.1 Table 7.12 uses Qe1 = 1518 "
            "against 1517 in Table 7.10; Example 7.8.2 cites 'Table 7.8' for its own Table 7.13.",
            (_l("Table 7.14", 17, "7.8.2"), _l("Table 7.12", 16, "7.8.1")), "printing",
            "Table 7.4 values are used; PCU totals agree with Tables 7.10/7.15 within 1 PCU/h.", ()),
    Erratum("E7-07", "Example 7.8.1 cites 'Equation 7.5'",
            "The examples number the selected Table 7.6 model as Equation 7.5 / 7.7 and the delay results as "
            "Equation 7.6 / 7.8; the chapter's equations are 7.1-7.4.", (_l("Example 7.8.1", 15, "7.8.1"),),
            "printing", "Cited as Table 7.6 and Eq 7.4.", ()),
    Erratum("E7-08", "Example 7.8.2 roundabout capacity sums",
            "Table 7.17 prints Cr3 = 1077 + 512 + 2733 + 472 = 4663, but the terms add to 4794; 4663 is the sum with "
            "C3 = 2602 from Table 7.16 (computed with Example 7.8.1's circulating flows). Cr1, Cr2 and Cr4 are also "
            "not the sums of their printed terms.", (_l("Table 7.17", 19, "7.8.2"),), "inconsistency",
            "Software Cr = 4788 PCU/h (combination 3, as the example); the delay-based LOS C is unaffected.", ()),
)


def by_id() -> dict[str, Erratum]:
    out = {e.id: e for e in CH7_ERRATA}
    if len(out) != len(CH7_ERRATA):
        raise ValueError("duplicate Chapter 7 erratum id")
    return out
