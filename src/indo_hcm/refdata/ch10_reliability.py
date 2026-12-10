"""Indo-HCM 2017 Chapter 10: Travel Time Reliability. Every value as printed, with source (R10-nn).
Tables 10.1-10.7 were checked against the page images (underlined '<' in Tables 10.3/10.5 is '≤').
Problems are in ch10_errata.py (E10-nn); nothing here is corrected."""

from __future__ import annotations

import re

from indo_hcm.core.sources import ref
from indo_hcm.refdata.schema import Band, BandTable, Coefficient, Rule

CORRIDORS = ("UNINTERRUPTED", "INTERRUPTED", "INTERURBAN")
LOS_TABLES = ("private_tt", "private_ttr", "brts", "bus", "two_wheeler", "car_4lane")
MEASURES = ("avg", "pt", "bt", "pti", "bti", "cv", "spread")
MEASURE_NAMES = {"avg": "Average travel time", "pt": "Planning time PT", "bt": "Buffer time BT",
                 "pti": "Planning time index PTI", "bti": "Buffer time index BTI", "cv": "Coefficient of variation",
                 "spread": "T90 - T10"}
LABELS = ("A", "B", "C", "D", "E")


def s10(item, page, section=None, note=None):
    return ref(10, item, page, section, note)


_NUM = r"(\d+(?:\.\d+)?)"


def _band(label: str, printed: str) -> Band:
    t = printed.replace("–", "-").replace(" ", "")
    if m := re.fullmatch(r"<" + _NUM, t):
        return Band(label, printed, None, float(m[1]), None, False)
    if m := re.fullmatch(r"≤" + _NUM, t):
        return Band(label, printed, None, float(m[1]), None, True)
    if m := re.fullmatch(r">" + _NUM, t):
        return Band(label, printed, float(m[1]), None, False, None)
    if m := re.fullmatch(r">" + _NUM + "-" + _NUM, t):
        return Band(label, printed, float(m[1]), float(m[2]), False, True)
    if m := re.fullmatch(_NUM + "-" + _NUM, t):
        return Band(label, printed, float(m[1]), float(m[2]), None, None)
    raise ValueError(f"unparsed band {printed!r}")


def _table(rid, name, unit, item, page, section, printed, notes=(), errata=()):
    return BandTable(rid, name, unit, s10(item, page, section),
                     tuple(_band(lab, p) for lab, p in zip(LABELS, printed)), notes=notes, errata=errata)


# (table key, corridor or "", measure) -> BandTable
TABLES: dict[tuple[str, str, str], BandTable] = {}


def _add(key, corridor, measure, rid, unit, item, page, section, printed, notes=(), errata=()):
    name = f"{item}: {MEASURE_NAMES[measure]}" + (f", {corridor.lower()} corridor" if corridor else "")
    TABLES[(key, corridor, measure)] = _table(rid, name, unit, item, page, section, printed, notes, errata)


_UNSIGNED = "Unsigned shared edges: setting S10-6 decides (E10-08)."
# Table 10.1 (p. 10-9), sec/km
for c, rows, sfx in (("UNINTERRUPTED", ("< 64", "64 - 80", "80 - 95", "95 - 136", "> 136"), "a"),
                     ("INTERRUPTED", ("< 75", "75 - 135", "135 -186", "186 - 279", "> 279"), "b"),
                     ("INTERURBAN", ("< 40", "40 - 46", "46 - 50", "50 - 65", "> 65"), "c")):
    _add("private_tt", c, "avg", f"R10-05{sfx}", "s/km", "Table 10.1", 9, "10.10", rows, (_UNSIGNED,), ("E10-08",))
# Table 10.2 (p. 10-10), seconds/km
_T102 = {"UNINTERRUPTED": (("< 73", "73 - 132", "132 - 209", "209 - 325", "> 325"),
                           ("< 5", "5 - 38", "38 - 128", "128 - 225", "> 225")),
         "INTERRUPTED": (("< 87", "87 - 171", "171 - 239", "239 - 317", "> 317"),
                         ("< 10", "10 - 38", "38 - 69", "69 - 174", "> 174")),
         "INTERURBAN": (("< 43", "43 - 63", "63 - 86", "86 - 132", "> 132"),
                        ("< 5", "5 - 14", "14 - 31", "31 - 73", "> 73"))}
for i, (c, (pt, bt)) in enumerate(_T102.items()):
    _add("private_ttr", c, "pt", f"R10-06{'abc'[i]}", "s/km", "Table 10.2", 10, "10.11.1", pt, (_UNSIGNED,),
         ("E10-01", "E10-08"))
    _add("private_ttr", c, "bt", f"R10-06{'def'[i]}", "s/km", "Table 10.2", 10, "10.11.1", bt, (_UNSIGNED,),
         ("E10-08",))
# Table 10.3 (p. 10-11), ratios
_T103 = {"UNINTERRUPTED": (("≤ 1.26", "> 1.26 - 2.00", "> 2.00 - 3.50", "> 3.50 - 5.50", "> 5.50"),
                           ("≤ 0.10", "> 0.10 - 0.50", "> 0.50 - 1.20", "> 1.20 - 2.20", "> 2.20")),
         "INTERRUPTED": (("≤ 1.60", "> 1.60 - 3.00", "> 3.00 - 4.50", "> 4.50 - 5.80", "> 5.80"),
                         ("≤ 0.10", "> 0.10 - 0.50", "> 0.31 - 0.70", "> 0.70 - 1.30", "> 1.30")),
         "INTERURBAN": (("≤ 1.00", "> 1.00 - 1.40", "> 1.40 - 1.90", "> 1.90 - 2.50", "> 2.50"),
                        ("≤ 0.05", "> 0.05 -0.30", "> 0.30 - 0.60", "> 0.60 - 1.30", "> 1.30"))}
for i, (c, (pti, bti)) in enumerate(_T103.items()):
    _add("private_ttr", c, "pti", f"R10-07{'abc'[i]}", "-", "Table 10.3", 11, "10.11.2", pti, errata=("E10-02",))
    _add("private_ttr", c, "bti", f"R10-07{'def'[i]}", "-", "Table 10.3", 11, "10.11.2", bti,
         errata=("E10-06",) if c == "INTERRUPTED" else ())
# Table 10.4 (p. 10-13) BRTS
for m, unit, rows, sfx in (("cv", "-", ("≤ 0.09", "> 0.09 - 0.17", "> 0.17 - 0.25", "> 0.25 - 0.35", "> 0.35"), "a"),
                           ("avg", "min/km", ("≤ 3.7", "> 3.7 - 7.0", "> 7.0 - 9.3", "> 9.3 - 11.4", "> 11.4"), "b"),
                           ("spread", "min/km", ("≤ 0.8", "> 0.8 - 1.5", "> 1.5 - 2.3", "> 2.3 - 3.1", "> 3.1"), "c")):
    _add("brts", "", m, f"R10-08{sfx}", unit, "Table 10.4", 13, "10.13", rows, errata=("E10-03",) if m == "cv" else ())
# Table 10.5 (p. 10-14) normal buses
for m, unit, rows, sfx in (
        ("cv", "-", ("≤ 0.15", "> 0.15 - 0.2", "> 0.2 - 0.23", "> 0.23 - 0.25", "> 0.25"), "a"),
        ("avg", "min/km", ("≤ 2.5", "> 2.5 - 2.8", "> 2.8 - 4.25", "> 4.25 - 4.75", "> 4.75"), "b"),
        ("pt", "min/km", ("≤ 0.5", "> 0.5 - 1.0", "> 1 - 2.0", "> 2 - 2.2", "> 2.2"), "c"),
        ("bt", "min/km", ("≤ 0.6", "> 0.6 - 0.8", "> 0.8 - 1.3", "> 1.3 - 1.6", "> 1.6"), "d"),
        ("bti", "%", ("≤ 15", "> 15 - 28", "> 28-30", "> 30-38", ">38"), "e"),
        ("pti", "-", ("≤ 1.8", "> 1.8 - 2.2", "> 2.2 - 2.4", "> 2.4 - 3.3", "> 3.3"), "f")):
    _add("bus", "", m, f"R10-09{sfx}", unit, "Table 10.5", 14, "10.14", rows,
         errata={"pt": ("E10-01",), "bti": ("E10-04",), "pti": ("E10-04",), "cv": ("E10-03",)}.get(m, ()))
# Table 10.6 (p. 10-14) two-wheelers
for m, unit, rows, sfx in (
        ("cv", "-", ("≤ 0.15", "> 0.15 – 0.28", "> 0.28 – 0.44", "> 0.44 – 0.57", "> 0.57"), "a"),
        ("avg", "min/km", ("≤ 1.79", ">1.79 – 2.21", ">2.21 – 2.58", ">2.58 – 3.08", ">3.08"), "b"),
        ("pt", "min/km", ("≤ 0.6", "> 0.6 – 1.0", "> 1.5 – 1.8", "> 1.8– 3.45", "> 3.45"), "c"),
        ("bt", "min/km", ("≤ 0.16", "> 0.16 – 0.31", "> 0.31 – 0.61", "> 0.61 – 1.31", ">1.31"), "d"),
        ("bti", "%", ("≤ 11", "> 11 – 16", "> 16 – 23.2", "> 23.2– 40", "> 40"), "e"),
        ("pti", "-", ("≤ 1.65", "> 1.65 – 2.1", "> 2.1 – 2.78", "> 2.78 – 3.55", "> 3.55"), "f")):
    _add("two_wheeler", "", m, f"R10-10{sfx}", unit, "Table 10.6", 14, "10.15", rows,
         errata={"pt": ("E10-01", "E10-05"), "bti": ("E10-04",), "pti": ("E10-04",), "cv": ("E10-03",)}.get(m, ()))
# Table 10.7 (p. 10-15) cars, four-lane divided urban road
for m, unit, rows, sfx in (
        ("cv", "-", ("< 0.3", "0.3 - 0.35", "0.35 - 0.4", "0.4 - 0.5", "> 0.5"), "a"),
        ("avg", "min/km", ("< 2.1", "2.1 - 2.6", "2.6 - 3.0", "3 - 3.5", "> 3.5"), "b"),
        ("pt", "min/km", ("< 0.45", "0.45 - 0.8", "0.8 - 1", "1 - 1.3", "> 1.3"), "c"),
        ("bt", "min/km", ("< 0.3", "0.3 - 0.5", "0.5 - 0.7", "0.7 - 1", "> 1"), "d"),
        ("pti", "-", ("< 1.1", "1.1 - 1.4", "1.4 - 1.6", "1.6 - 1.8", "> 1.8"), "e")):
    _add("car_4lane", "", m, f"R10-11{sfx}", unit, "Table 10.7", 15, "10.16", rows, (_UNSIGNED,),
         {"pt": ("E10-01", "E10-08"), "pti": ("E10-04", "E10-08"), "cv": ("E10-03", "E10-08")}.get(m, ("E10-08",))
         + ("E10-07",))

SCOPE = Rule("R10-01", "travel time reliability as a performance measure for interurban and urban corridors",
             "LOS from field travel-time data (Tables 10.1-10.7); the chapter has no predictive model. LOS A to E.",
             s10("Section 10.6", 5, "10.6"))
CV_RULE = Rule("R10-02", "Coefficient of Variation = (CV) Standard Deviation / Average Travel Time x 100 %",
               "CV = SD / average travel time (Eq 10.3).", s10("Equation 10.3", 3, "10.3"), errata=("E10-03",))
BUFFER = Rule("R10-03", "Buffer Time ... the difference of planning time and average travel time; BTI = (95th "
                        "Percentile Travel Time - Average Travel Time) / Average Travel Time",
              "BT = T95 - average (planning time = T95); BTI = BT / average (Eq 10.4).", s10("Equation 10.4", 3, "10.3"))
PLANNING = Rule("R10-04", "Planning Time Index (PTI) = 95th Percentile Travel Time / Free Flow Travel Time",
                "PTI = T95 / free-flow travel time (Eq 10.5).", s10("Equation 10.5", 3, "10.3"), errata=("E10-02",))
EX_PT = Rule("R10-12", "PT has been calculated as difference between the 90th percentile and 10th percentile travel "
                       "times for each of the 1-hour time interval.",
             "Example 10.17.2 reading of PT: (T90 - T10) per km; percentiles normalised by the segment length.",
             s10("Example 10.17.2", 16, "10.17.2"), errata=("E10-01",))
RECOMMEND = Rule("R10-13", "PT can be a better reliability measure for LOS evaluation on urban arterial corridors ... "
                           "PTI is more appropriate performance measure than the BTI",
                 "Recommended measures for private vehicles: PT (Table 10.2) and PTI (Table 10.3), as in Example "
                 "10.17.2.", s10("Section 10.11", 10, "10.11"))
P95 = Coefficient("R10-14a", "Percentile of the planning time", "95", "%", s10("Equation 10.4", 3, "10.3"))
P90 = Coefficient("R10-14b", "Upper percentile of the travel-time spread", "90", "%", s10("Table 10.4", 13, "10.13"))
P10 = Coefficient("R10-14c", "Lower percentile of the travel-time spread", "10", "%", s10("Table 10.4", 13, "10.13"))
SEC_PER_MIN = Coefficient("R10-15", "Seconds per minute (Tables 10.1-10.2 in sec/km; 10.4-10.7 in minutes/km)", "60",
                          "s/min", s10("Table 10.2", 10, "10.11.1"))

COEFFICIENTS = (P95, P90, P10, SEC_PER_MIN)
RULES = (SCOPE, CV_RULE, BUFFER, PLANNING, EX_PT, RECOMMEND)
VALUE_SETS = ()
MODELS = ()
GRIDS = ()
BAND_TABLES = tuple(TABLES.values())
TABLE_MEASURES = {k: tuple(m for (t, c, m) in TABLES if t == k and c in ("", CORRIDORS[0])) for k in LOS_TABLES}
TABLE_ITEMS = {"private_tt": "Table 10.1", "private_ttr": "Tables 10.2 and 10.3", "brts": "Table 10.4",
               "bus": "Table 10.5", "two_wheeler": "Table 10.6", "car_4lane": "Table 10.7"}
