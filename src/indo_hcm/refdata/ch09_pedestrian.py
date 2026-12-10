"""Indo-HCM 2017 Chapter 9: Pedestrian Facilities. Every value as printed, with source (R9-nn).
Problems are in ch09_errata.py (E9-nn); nothing here is corrected."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.schema import Band, BandTable, Coefficient, GridTable, Rule

LAND_USES = ("COMMERCIAL", "INSTITUTIONAL", "TERMINAL", "RECREATIONAL", "RESIDENTIAL")
FACILITIES = ("footpath", "crosswalk", "stairway", "fob")
OBSTACLES = ("BENCH", "KERB_DIVIDED", "KERB_BIDIRECTIONAL", "WALL", "GUARDRAIL", "HAWKERS", "LIGHT_POLE",
             "TRAFFIC_SIGNS", "SIGNAL_POLES")
ATTRIBUTES = ("surface", "width", "obstruction", "vehicle_conflict", "continuity", "encroachment", "crossing",
              "security", "comfort", "environment")


def s9(item, page, section=None, note=None):
    return ref(9, item, page, section, note)


SCOPE = Rule("R9-01", "PLOS for Footpaths ... Crosswalks ... Stairways and FOBs are presented in Table 9.10 to 9.13",
             "Four facility types, each with its own PLOS table; plus the Walkability Index (QOS) for footpaths.",
             s9("Section 9.7.1", 12, "9.7.1"))
DESIGN_RULE = Rule("R9-02", "During the course of design of any type of pedestrian facility, it would be prudent to "
                            "achieve LOS B or LOS C in case of any physical constraints. Under no circumstances, LOS "
                            "can be worse than LOS C.", "Design target LOS B (C under constraints); never worse than C.",
                   s9("Section 9.7.1", 12, "9.7.1"))
# Table 9.7 (p. 9-11)
_T97 = {"BENCH": ("Bench", "0.3", "0.5"), "KERB_DIVIDED": ("Kerb (in case of Divided Carriageway)", "0.1", "0.2"),
        "KERB_BIDIRECTIONAL": ("Kerb (in case of Bidirectional)", "0.2", "0.4"), "WALL": ("Wall", "0.4", "0.6"),
        "GUARDRAIL": ("Guardrails", "0.4", "0.6"), "HAWKERS": ("Hawkers", "0.3", "0.5"),
        "LIGHT_POLE": ("Light Pole", "0.8", "1.1"), "TRAFFIC_SIGNS": ("Traffic Signs", "0.6", "0.8"),
        "SIGNAL_POLES": ("Traffic Signal Poles and Boxes", "0.9", "1.2")}
SHY = GridTable("R9-03", "Shy distances (Table 9.7)", "m", s9("Table 9.7", 11, "9.6.1"), OBSTACLES, ("low", "high"),
                {(k, c): v for k, (_, lo, hi) in _T97.items() for c, v in (("low", lo), ("high", hi))},
                row_labels_as_printed={k: lab for k, (lab, _, _) in _T97.items()},
                notes=("Lower value: moderate obstruction; higher value: high obstruction; middle value when the "
                       "degree of obstruction is not known.",))
SHY_RULE = Rule("R9-04", "In the absence of specific information regarding the degree of obstruction middle value can "
                         "be used for calculation of effective width.", "Effective width = width - shy distances "
                                                                        "(middle value by default).",
                s9("Section 9.6.1", 11, "9.6.1"))


def _asc(rid, name, unit, item, page, rows, notes=(), errata=()):
    """rows: (label, printed, lower, upper, lower_inclusive, upper_inclusive)."""
    return BandTable(rid, name, unit, s9(item, page, "9.7.1"), tuple(Band(*r) for r in rows), notes=notes,
                     errata=errata)


_F_NOTE = "F printed as 'Variable'; the software classes flows above the E row as F (E9-02)."
# Table 9.10 (p. 9-12): A <= a, B > a - b, ..., E > d - e, F above
_T910 = {"COMMERCIAL": ("13", "13-19", "19-30", "30-47", "41-69"), "INSTITUTIONAL": ("13", "13 - 19", "19 - 27",
                                                                                     "27 - 36", "36 - 42"),
         "TERMINAL": ("15", "15 - 26", "26 - 32", "32 - 68", "68 - 78"),
         "RECREATIONAL": ("12", "12 - 20", "20 - 32", "32 - 54", "54 - 91"),
         "RESIDENTIAL": ("16", "16 - 23", "23 - 34", "34 - 47", "47 - 59")}


def _flow_rows(a, ranges):
    rows = [("A", f"≤ {a}", None, float(a), None, True)]
    for lab, r in zip("BCDE", ranges):
        lo, hi = (float(x) for x in r.replace(" ", "").split("-"))
        rows.append((lab, f"> {r}", lo, hi, False, True))
    rows.append(("F", "Variable", rows[-1][3], None, False, None))
    return rows


FOOTPATH = {lu: _asc(f"R9-05{chr(97 + i)}", f"Footpath PLOS, {lu.lower()} (Table 9.10)", "ped/min/m", "Table 9.10", 12,
                     _flow_rows(a, rest), (_F_NOTE,), ("E9-02",) + (("E9-03",) if lu == "COMMERCIAL" else ()))
            for i, (lu, (a, *rest)) in enumerate(_T910.items())}
CROSSWALK = _asc("R9-06", "Crosswalk PLOS by average pedestrian delay (Table 9.11)", "s", "Table 9.11", 13, (
    ("A", "≤5", None, 5.0, None, True), ("B", "5 - 10", 5.0, 10.0, None, None), ("C", "11 - 25", 11.0, 25.0, None, None),
    ("D", "26 - 45", 26.0, 45.0, None, None), ("E", "46 - 80", 46.0, 80.0, None, None),
    ("F", "> 80", 80.0, None, False, None)), errata=("E9-04",))
STAIR_FLOW = _asc("R9-07a", "Stairway PLOS by flow (Table 9.12)", "ped/min/m", "Table 9.12", 13,
                  _flow_rows("10", ("10 - 22", "22 - 46", "46 - 55", "55 - 70")), (_F_NOTE,), ("E9-02",))
# speed and space: higher is better; stored ascending (F first)
STAIR_SPEED = _asc("R9-07b", "Stairway PLOS by speed (Table 9.12)", "m/min", "Table 9.12", 13, (
    ("F", "- (below E)", None, 24.2, None, True), ("E", ">24.2 - 28.2", 24.2, 28.2, False, True),
    ("D", ">28.2 - 31.2", 28.2, 31.2, False, True), ("C", "> 31.2 - 37.2", 31.2, 37.2, False, True),
    ("B", "> 37.2 - 42.6", 37.2, 42.6, False, False), ("A", "≥ 42.6", 42.6, None, True, None)),
    ("Bands listed from F to A. F is '-' in the table: values at or below the E lower limit (E9-02).",), ("E9-02",))
STAIR_SPACE = _asc("R9-07c", "Stairway PLOS by space (Table 9.12)", "m2/ped", "Table 9.12", 13, (
    ("F", "- (below E)", None, 0.40, None, True), ("E", "> 0.40 - 0.50", 0.40, 0.50, False, True),
    ("D", "> 0.50 - 0.75", 0.50, 0.75, False, True), ("C", "> 0.75 - 1.50", 0.75, 1.50, False, True),
    ("B", "> 1.50 - 2.5", 1.50, 2.5, False, False), ("A", "≥ 2.5", 2.5, None, True, None)),
    ("Bands listed from F to A (E9-02).",), ("E9-02",))
FOB_FLOW = _asc("R9-08a", "FOB PLOS by flow (Table 9.13)", "ped/min/m", "Table 9.13", 13,
                _flow_rows("12", ("12 - 17", "17 - 27", "27 - 38", "38 - 52")), (_F_NOTE,), ("E9-02",))
FOB_SPEED = _asc("R9-08b", "FOB PLOS by speed (Table 9.13)", "m/min", "Table 9.13", 13, (
    ("F", "< 30.91", None, 30.91, None, False), ("E", "> 30.91 - 45.65", 30.91, 45.65, False, True),
    ("D", "> 45.65 - 51.08", 45.65, 51.08, False, True), ("C", "> 51.08 - 55.03", 51.08, 55.03, False, True),
    ("B", "> 55.03 - 56.78", 55.03, 56.78, False, False), ("A", "≥ 56.78", 56.78, None, True, None)),
    ("Bands listed from F to A.",))
FOB_SPACE = _asc("R9-08c", "FOB PLOS by space (Table 9.13)", "m2/ped", "Table 9.13", 13, (
    ("F", "< 0.6", None, 0.6, None, False), ("E", "> 0.6 - 1.2", 0.6, 1.2, False, True),
    ("D", "> 1.2 - 1.9", 1.2, 1.9, False, True), ("C", "> 1.9 - 3.3", 1.9, 3.3, False, True),
    ("B", "> 3.3 - 4.9", 3.3, 4.9, False, True), ("A", "≥ 4.89", 4.89, None, True, None)),
    ("Bands listed from F to A. B upper 4.9 overlaps A '≥ 4.89' (E9-05).",), ("E9-05",))
QOS = _asc("R9-09", "Quality of service by Walkability Index (Table 9.14)", "WI", "Table 9.14", 16, (
    ("E", "< 52", None, 52.0, None, False), ("D", "< 70 - 52", 52.0, 70.0, True, False),
    ("C", "< 106 - 70", 70.0, 106.0, True, False), ("B", "< 124 - 106", 106.0, 124.0, True, False),
    ("A", "≥ 124", 124.0, None, True, None)), ("Bands listed from E to A; there is no QOS F.",))
WI_RULE = Rule("R9-10", "Walkability Index: QOS = sum i=1..10 Ai * Bi Equation 9.9",
               "WI = sum of importance weight Ai (Table 9E.5, by land use) x satisfaction rating Bi (1-5, Table 9E.4).",
               s9("Equation 9.9", 16, "9.8"))
# Table 9E.5 (p. 9-35): importance weights by land use
_T9E5 = {"surface": ("3.37", "3.48", "3.59", "2.67", "2.58"), "width": ("2.91", "3.35", "3.39", "2.18", "2.95"),
         "obstruction": ("2.68", "3.22", "3.07", "2.06", "3.44"),
         "vehicle_conflict": ("2.69", "3.16", "3.08", "2.39", "3.20"),
         "continuity": ("2.03", "2.32", "2.45", "1.79", "2.80"), "encroachment": ("2.73", "3.10", "2.92", "3.08", "2.89"),
         "crossing": ("3.02", "3.17", "3.14", "2.26", "3.18"), "security": ("2.66", "3.05", "3.37", "2.22", "3.11"),
         "comfort": ("2.2", "2.74", "2.58", "1.70", "3.22"), "environment": ("2.09", "2.98", "2.96", "1.92", "2.66")}
_T9E5_COLS = ("RESIDENTIAL", "COMMERCIAL", "INSTITUTIONAL", "TERMINAL", "RECREATIONAL")
WEIGHTS = GridTable("R9-11", "Importance weights Ai by land use (Table 9E.5)", "-", s9("Table 9E.5", 35, "9E"),
                    ATTRIBUTES, _T9E5_COLS, {(a, c): v for a, vals in _T9E5.items() for c, v in zip(_T9E5_COLS, vals)})
CROSSWALK_RULE = Rule("R9-12", "calculate the average delay faced by pedestrians based on the field observations",
                      "Crosswalk PLOS needs field-observed pedestrian delay; the chapter has no delay model.",
                      s9("Section 9.7.2.2", 14, "9.7.2.2"))

SPACE_RULE = Rule("R9-13", "Qp = vp / s  Equation 9.2", "Pedestrian space S = Vp / Qp (m2/ped) from speed and unit flow.",
                  s9("Equation 9.2", 9, "9.5.1"))
STAIR_FOB_RULE = Rule("R9-14", "Estimation of effective width of the facility ... deducting shy distance",
                      "Stairways and FOBs: PLOS from peak unit flow on the effective width (Figures 9.15, 9.16).",
                      s9("Section 9.7.2.3", 15, "9.7.2.3"))

GROWTH_RULE = Rule("R9-16", "Determination of LOS considering 3 % growth rate, after one year, 15 min peak flow rate = "
                                     "1030 pedestrians per 15 min", "The peak count is grown before the unit flow is "
                                     "computed (no formula printed, E9-10).", s9("Example Problem 1", 17, "9.9.1"))
WIDTH_RULE = Rule("R9-17", "Walkway width = 1800 / (15 * 30) = 4 m; Modified width considering shy away distance = 4 + 1 "
                           "= 5 m", "Required width = count / (period x design unit flow) + shy distances.",
                  s9("Example Problem 2", 18, "9.9.2"))
RATING_MIN = Coefficient("R9-15a", "Lowest satisfaction rating (1 = poor)", "1", "-", s9("Example Problem 3", 18, "9.9.3"))
RATING_MAX = Coefficient("R9-15b", "Highest satisfaction rating (5 = excellent)", "5", "-",
                         s9("Example Problem 3", 18, "9.9.3"))

COEFFICIENTS = (RATING_MIN, RATING_MAX)
RULES = (SCOPE, DESIGN_RULE, SHY_RULE, WI_RULE, CROSSWALK_RULE, SPACE_RULE, STAIR_FOB_RULE, GROWTH_RULE, WIDTH_RULE)
VALUE_SETS = ()
MODELS = ()
GRIDS = (SHY, WEIGHTS)
BAND_TABLES = (*FOOTPATH.values(), CROSSWALK, STAIR_FLOW, STAIR_SPEED, STAIR_SPACE, FOB_FLOW, FOB_SPEED, FOB_SPACE, QOS)
