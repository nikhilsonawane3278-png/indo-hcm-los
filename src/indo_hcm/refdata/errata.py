"""Register of known errors, inconsistencies and ambiguities in Indo-HCM 2017 Chapter 6.

Policy (approved 2026-12-10): the software never silently corrects the manual.
Each item is recorded here with where it occurs, what the software does about
it, and which reference-data entries or interpretation settings it affects.
Reference-data entries cite these ids in their ``errata`` field.

Classes:
  printing        - typographical/numbering error with no effect on a correct calculation
  inconsistency   - the manual uses different values or conventions in different places
  definition      - a symbol's printed definition conflicts with how the method must work
  conflict        - two places in the manual state different rules
  ambiguity       - the manual does not say enough to decide (needs an interpretation setting)
"""

from __future__ import annotations

from dataclasses import dataclass

from indo_hcm.core.sources import SourceRef, ch6

CLASSES = ("printing", "inconsistency", "definition", "conflict", "ambiguity")


@dataclass(frozen=True)
class Erratum:
    id: str
    title: str
    description: str
    locations: tuple[SourceRef, ...]
    classification: str
    software_handling: str
    affects: tuple[str, ...] = ()  # refdata ids, equation ids, setting ids (S1..S12)
    found_in: str = "checklist"  # "checklist" (pre-check) or "step-A recheck"

    def __post_init__(self) -> None:
        if self.classification not in CLASSES:
            raise ValueError(f"{self.id}: unknown classification {self.classification!r}")
        if not self.locations:
            raise ValueError(f"{self.id}: at least one location is required")


CH6_ERRATA: tuple[Erratum, ...] = (
    Erratum(
        "E6-01", "Example 1 uses demand x PHF as the analysis volume",
        "Table 6.9 lists 'Peak Hour Volume' = 0.9 x demand (842, 770, 680, 528) and uses it for X and delay, "
        "whereas Eq. 6.1 gives v = V/PHF.",
        (ch6("Table 6.9", 16, section="6.10.1"), ch6("Equation 6.1", 6, section="6.5.3.1")),
        "inconsistency",
        "Setting S1 (approved): Eq. 6.1 for all user calculations; the V x PHF convention is used only inside "
        "the Example 1 reproduction test and is disclosed in the validation report.",
        ("Eq 6.1", "S1"),
    ),
    Erratum(
        "E6-02", "cSI defined as intersection capacity, but examples use movement-group capacity",
        "The legend of Eq. 6.11-6.14 defines cSI as 'Capacity of the candidate signalized intersection'. Both "
        "worked examples reproduce only when the movement group's own capacity is used.",
        (ch6("Equation 6.11 legend", 14, section="6.8.1"),),
        "definition",
        "Setting S2 (approved): movement-group capacity; intersection-capacity alternative kept for comparison.",
        ("Eq 6.11", "Eq 6.12", "Eq 6.13", "S2"),
    ),
    Erratum(
        "E6-03", "Wrong equation numbers in cross-references",
        "Text calls the delay model 'Equation 6.8' (it is Eq. 6.9-6.12); Table 6.6 cites fbb as 'Equation 6.3' "
        "and fbr as 'Equation 6.4' (they are 6.4 and 6.5); Annexure 6C cites USF0 as 'Equation 6.1' (it is 6.2).",
        (ch6("Section 6.8.1", 14, section="6.8.1"), ch6("Table 6.6", 12, section="6.6"),
         ch6("Annexure 6C", 30, section="Annexure 6C")),
        "printing",
        "None needed; the software cites the correct equation numbers.",
        ("Eq 6.4", "Eq 6.5", "Eq 6.9"),
    ),
    Erratum(
        "E6-04", "Wrong table and section numbers in the worked examples",
        "Example 1 cites Table 6.6 for LOS (it is Table 6.7); figures and tables title the examples "
        "'Example: 6.9.1' and '6.9.2' although they are Sections 6.10.1 and 6.10.2.",
        (ch6("Table 6.12", 19, section="6.10.1"), ch6("Figure 6.2", 16, section="6.10.1")),
        "printing",
        "None needed.",
    ),
    Erratum(
        "E6-05", "Cycle length computed differently in the two examples",
        "Example 1 uses C = 112 s = 4 x (25 + 3) (greens plus amber); Example 2 uses C = 110 s, the sum of the "
        "green times only.",
        (ch6("Table 6.10", 17, section="6.10.1"), ch6("Table 6.14", 20, section="6.10.2")),
        "inconsistency",
        "Cycle length is a user input; setting S12 warns when C differs from the sum of phase intervals. "
        "Example tests use each example's own C.",
        ("S12",),
    ),
    Erratum(
        "E6-06", "Example 2 right-turn width: printed 3.5 m, calculated with 2.5 m",
        "Right-turn SF 1575 = 2.5 x 630, but Table 6.13 gives 3.5 m; Annexure 6G.3 says 3 m.",
        (ch6("Table 6.15", 21, section="6.10.2"), ch6("Table 6.13", 20, section="6.10.2"),
         ch6("Annexure 6G.3", 41, section="6G.3")),
        "inconsistency",
        "Setting S10 (approved): width is user input; 3 m shown as a hint only. The Example 2 test reproduces "
        "1575 using w = 2.5 m and states why.",
        ("R6-08c", "S10"),
    ),
    Erratum(
        "E6-07", "Example 2 bus blockage factors do not match the printed bus data",
        "fbb 0.792 corresponds to nB = 97 at w = 7 m and 0.756 to about nB = 114; Table 6.13 gives 150 and 145, "
        "and gives bus bays on NB and EB (which would make fbb = 1).",
        (ch6("Table 6.15", 21, section="6.10.2"), ch6("Table 6.13", 20, section="6.10.2")),
        "inconsistency",
        "The Example 2 test uses the printed factors and records the mismatch.",
        ("Eq 6.4",),
    ),
    Erratum(
        "E6-08", "Example 2 EB and WB data swapped between tables",
        "Approach data for EB and WB in Table 6.13 appear under the other approach in Tables 6.15 and 6.16.",
        (ch6("Table 6.13", 20, section="6.10.2"), ch6("Table 6.15", 21, section="6.10.2"),
         ch6("Table 6.16", 22, section="6.10.2")),
        "printing",
        "The Example 2 test follows Tables 6.15/6.16 and records the swap.",
    ),
    Erratum(
        "E6-09", "Example 2 right-turn shares stated three different ways",
        "Table 6.13 gives 0.20 and 0.22; the text says 7 % NB and 10 % SB; the calculation uses 7 % SB and 10 % NB.",
        (ch6("Table 6.13", 20, section="6.10.2"), ch6("Section 6.10.2", 19, section="6.10.2")),
        "inconsistency",
        "The Example 2 test uses the shares the calculation used and records the conflict.",
    ),
    Erratum(
        "E6-10", "fbr width condition: 'w >= 7 m' vs 'more than 7 m'",
        "Main text (p. 6-11) and Table 6.6 say 7 m or more; Annexure 6G.3 says 'lane width more than 7 m'.",
        (ch6("Section 6.6.2", 11, section="6.6.2"), ch6("Table 6.6", 12, section="6.6"),
         ch6("Annexure 6G.3", 41, section="6G.3")),
        "conflict",
        "Setting S9 default: main text (w >= 7 m).",
        ("R6-08b", "R6-11e", "S9"),
    ),
    Erratum(
        "E6-11", "LOS tables: no inequality signs (Table 6.7) and gaps (Table 6.8)",
        "Table 6.7 prints '20', '20 and 40', ... so values exactly on 20, 40, 65, 95, 130 fit two rows; "
        "Table 6.8 leaves gaps (0.45-0.46, 0.75-0.76, 0.95-0.96, 1.05-1.06).",
        (ch6("Table 6.7", 15, section="6.9.1"), ch6("Table 6.8", 15, section="6.9.2")),
        "ambiguity",
        "Setting S6 (approved): worse LOS at boundaries and in gaps, disclosed on results and reports.",
        ("R6-14", "R6-15", "S6"),
    ),
    # Found while re-checking every value for Step A
    Erratum(
        "E6-12", "Table 6.6: value missing in the fbb 'Other Situations' cell",
        "Printed as 'fbb = in any of the following situations'; the value 1 is missing. Sec. 6.6.1 states the "
        "factor is taken as 1 in these cases.",
        (ch6("Table 6.6", 12, section="6.6"), ch6("Section 6.6.1", 10, section="6.6.1")),
        "printing",
        "Rule R6-11a is stored as printed; the engine applies fbb = 1 on the authority of Sec. 6.6.1 (R6-11g).",
        ("R6-11a",),
        found_in="step-A recheck",
    ),
    Erratum(
        "E6-13", "Cycle length notation: C, Cy_Time and CY_Time used for the same quantity",
        "Eq. 6.6 prints C in the equation and 'Cy_Time' in the legend; Eq. 6.8 prints CY_Time in the equation "
        "and C in the legend; Eq. 6.6 legend writes capacity as 'Ci' though the equation uses ci.",
        (ch6("Equation 6.6", 12, section="6.7.1"), ch6("Equation 6.8", 13, section="6.7.2")),
        "printing",
        "None needed; the software uses one symbol, C (s).",
        ("Eq 6.6", "Eq 6.8"),
        found_in="step-A recheck",
    ),
    Erratum(
        "E6-14", "Eq. 6.16 legend mislabels the delays",
        "Legend reads 'di = Average control delay of a specific approach A' and 'dA = Average control delay for "
        "movement group i'; the equation dI = Sum(dA x VA)/Sum(VA) needs dI = intersection delay and "
        "dA = approach delay (as defined under Eq. 6.15).",
        (ch6("Equation 6.16", 14, section="6.8.2"),),
        "printing",
        "The software uses the definitions of Eq. 6.15 and the printed form of Eq. 6.16.",
        ("Eq 6.16",),
        found_in="step-A recheck",
    ),
    Erratum(
        "E6-15", "Eq. 6D.1 symbol and unit",
        "The equation prints 'I' for the count interval, the legend defines 'CI'; the text gives the unit of "
        "stopped delay as '(vehicles/second)' while the legend gives seconds per PCU.",
        (ch6("Equation 6D.1", 31, section="Annexure 6D"),),
        "printing",
        "Field method is documentation only in this release; the record uses CI and s/PCU.",
        ("Eq 6D.1", "R6-16a"),
        found_in="step-A recheck",
    ),
    Erratum(
        "E6-16", "Annexure 6G.4: symbol missing in 'takes a value of 1'",
        "'When there is only anticipation effect and there is no flare effect, takes a value of 1' omits the "
        "symbol. Table 6.5's 'Only Anticipation Effect' column is reproduced exactly by Eq. 6G.5 with SR = 1, "
        "so the missing symbol is SR.",
        (ch6("Annexure 6G.4", 43, section="6G.4"),),
        "printing",
        "Recorded only. Table 6.5 is the default method (S7); the consistency check is a test.",
        ("Eq 6G.5",),
        found_in="step-A recheck",
    ),
    Erratum(
        "E6-17", "PCU validity limit worded two ways",
        "Text above Table 6.3: proportion of buses and HCV 'less than 15% each'; footnote: 'not more than 15 %'. "
        "They differ only at exactly 15 %.",
        (ch6("Table 6.3", 7, section="6.5.3.1"),),
        "conflict",
        "Validation warning uses the footnote (<= 15 % allowed) and the warning text quotes both wordings.",
        ("R6-03",),
        found_in="step-A recheck",
    ),
    # Found while building the engine (Step B)
    Erratum(
        "E6-18", "Eq. 6.14 as printed gives u < 0 (negative d3) whenever t = T and X < 1",
        "Eq. 6.14 prints u = 1 - cT/(Qb[1 - min(1,X)]) for t >= T. Eq. 6.13 gives t = T only when "
        "Qb >= cSI T [1 - min(1,X)]; with that, cT/(Qb[1 - min(1,X)]) exceeds 1 except when "
        "Qb[1 - min(1,X)] >= cT, so u is negative and Eq. 6.12 returns a negative initial-queue delay. "
        "For X >= 1 and Qb > 0 the printed u divides by zero. Neither worked example has an initial queue, "
        "so the manual offers no check.",
        (ch6("Equation 6.14", 13, section="6.8.1"), ch6("Equation 6.12", 13, section="6.8.1")),
        "definition",
        "Computed exactly as printed. If u < 0, or u is undefined, the analysis stops with an error naming "
        "this erratum; no corrected form is substituted. Analyses with Qb = 0 are unaffected.",
        ("Eq 6.12", "Eq 6.13", "Eq 6.14"),
        found_in="step-B engine",
    ),
    # Found during the worked-example validation (Step D)
    Erratum(
        "E6-19", "Example 1 WB: fbb printed 0.903 (cut off) and SF from it, but capacity from the unrounded SF",
        "Eq. 6.4 with nB = 45 gives fbb = 0.90357, which rounds to 0.904; Table 6.11 prints 0.903 (cut off, "
        "not rounded) and SF = 4551 = 7 x 720 x 0.903. With the unrounded factor SF = 4554. The printed WB "
        "capacity 895 matches 4554 (4554 x 22/112 = 894.5) and not 4551 (893.9).",
        (ch6("Table 6.11", 18, section="6.10.1"),),
        "printing",
        "The engine does not round intermediate values. The Example 1 test expects 4554 and records the printed 4551.",
        ("Eq 6.3",),
        found_in="step-D validation",
    ),
    Erratum(
        "E6-20", "Example 2: exclusive right-turn lanes 'Present' on SB and NB, yet fbr is applied",
        "Table 6.13 gives 'Presence/absence of exclusive lanes for an exclusive right phase: Present' for SB and "
        "NB, but Table 6.15 applies fbr = 0.762 to both through groups. Table 6.6 sets fbr = 1 when an exclusive "
        "right turning lane is present.",
        (ch6("Table 6.13", 20, section="6.10.2"), ch6("Table 6.15", 21, section="6.10.2"),
         ch6("Table 6.6", 12, section="6.6")),
        "inconsistency",
        "The Example 2 test reproduces the printed fbr by entering an exclusive right-turn phase without an "
        "exclusive right-turn lane, and records the conflict.",
        ("R6-11b", "Eq 6.5"),
        found_in="step-D validation",
    ),
    Erratum(
        "E6-21", "Example 2: three degree-of-saturation values differ from v/c in the third decimal",
        "With the volumes and capacities the example used, v/c is EB 0.840, NB 0.650 and NB right turn 0.655; "
        "Table 6.16 prints 0.839, 0.649 and 0.657. The other three X values agree. The printed delays and LOS "
        "are unaffected at printed precision.",
        (ch6("Table 6.16", 22, section="6.10.2"),),
        "printing",
        "The engine computes X = v/c (Eq. 6.7). The test records the printed values next to the computed ones.",
        ("Eq 6.7",),
        found_in="step-D validation",
    ),
    Erratum(
        "E6-22", "Labels in the worked-example tables",
        "Tables 6.11 and 6.15 give the saturation-flow unit as PCU/hour/m (it is PCU/h, Eq. 6.3); Tables 6.12 "
        "and 6.16 label movement-group delays as 'Approach delay (Ref. Equation 6.15)' (Example 2 prints SB "
        "through and SB right turn separately); Example 2 text cites 'Section 6.9.1' for the capacity model; "
        "Table 6.9 gives a surge ratio 1.15 for SB where only the anticipation effect is present, a case in which "
        "Table 6.5 uses no surge ratio.",
        (ch6("Table 6.11", 18, section="6.10.1"), ch6("Table 6.15", 21, section="6.10.2"),
         ch6("Table 6.12", 19, section="6.10.1"), ch6("Table 6.16", 22, section="6.10.2"),
         ch6("Table 6.9", 17, section="6.10.1")),
        "printing",
        "None needed; the software labels group delay (Eq. 6.9) and approach delay (Eq. 6.15) separately.",
        found_in="step-D validation",
    ),
)


def by_id() -> dict[str, Erratum]:
    out: dict[str, Erratum] = {}
    for e in CH6_ERRATA:
        if e.id in out:
            raise ValueError(f"duplicate erratum id {e.id}")
        out[e.id] = e
    return out
