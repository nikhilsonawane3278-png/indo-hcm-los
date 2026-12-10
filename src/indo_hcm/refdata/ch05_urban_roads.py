"""Indo-HCM 2017 Chapter 5: Urban Roads (mid-block segments). Every value as printed, with source (R5-nn).
Problems are in ch05_errata.py (E5-nn); nothing here is corrected."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.schema import Band, BandTable, Coefficient, LinearModel, LinearTerm, RangeValue, Rule, ValueSet

TWO, FOUR, SIX, EIGHT, TEN = "TWO_LANE_UNDIVIDED", "FOUR_LANE_DIVIDED", "SIX_LANE_DIVIDED", "EIGHT_LANE_DIVIDED", \
    "TEN_LANE_DIVIDED"
ROAD_TYPES = (TWO, FOUR, SIX, EIGHT, TEN)
DIVIDED_TYPES = (FOUR, SIX, EIGHT, TEN)
CLASSES = ("TW", "AUTO", "CAR", "BUS", "MB", "LCV", "TAT", "MAT", "TT", "CYCLE", "CYR")
# Se variable groups (Sec. 5.4.3, p. 5-9): LCV = LCV + mini bus, HV = TAT + MAT + TT, NMT = bicycle + cycle rickshaw
SE_GROUPS = {"TW": ("TW",), "AUTO": ("AUTO",), "LCV": ("LCV", "MB"), "BUS": ("BUS",), "HV": ("TAT", "MAT", "TT"),
             "NMT": ("CYCLE", "CYR")}


def s5(item, page, section=None, note=None):
    return ref(5, item, page, section, note)


SCOPE = Rule("R5-01", "This chapter describes the procedures for calculation of capacity and performance measures of two "
                      "lane undivided and four to ten lanes divided urban roads in India",
             "Urban road mid-block segments: two-lane undivided (7.5 m) and four/six/eight/ten-lane divided "
             "(7.5/11/14.5/18 m per direction).", s5("Section 5.1", 1, "5.1"))
BASE_SECTION = Rule("R5-02", "part of a straight urban road segment located in plain terrain; free from roadside "
                             "frictions like the presence of bus stops, on-street parking, pedestrian crossing ...; "
                             "located at a distance of 500 meters from the upstream intersection",
                    "Base section: straight, plain, no side friction, 500 m from the upstream intersection.",
                    s5("Section 5.3", 3, "5.3"))

# Table 5.2 (p. 5-5): (key, label, undivided range, undivided median, divided range, divided median); None = '-'
_T52 = (("TW", "Two Wheeler (TW)", "0.10 - 0.31", "0.20", "0.10 - 0.45", "0.22"),
        ("AUTO", "Auto rickshaw (Auto)", "0.33 -2.65", "0.73", "0.38 - 2.11", "0.90"),
        ("CAR", "Car (Small and Big Car)", "1.00", "1.00", "1.00", "1.00"),
        ("BUS", "Bus (B)", "1.79 - 6.5", "3.77", "1.99 - 6.0", "4.60"),
        ("MB", "Mini Bus (MB)", "1.36 - 3.11", "1.80", "1.62 - 4.10", "2.07"),
        ("LCV", "Light Commercial Vehicle (LCV)", "2.10 - 3.49", "2.30", "2.10 - 4.50", "2.38"),
        ("TAT", "Two / Three Axle Truck (TAT)", "2.70 - 4.81", "3.70", "2.70 - 7.50", "3.90"),
        ("MAT", "Multi Axle Truck (MAT)", "-", None, "3.30 - 7.90", "5.90"),
        ("TT", "Tractor Trailer Combination", "-", "4.50", "2.51 - 5.89", "5.40"),
        ("CYCLE", "Bicycle", "0.34 - 0.50", "0.39", "0.30 - 0.80", "0.42"),
        ("CYR", "Cycle Rickshaw", "-", "1.80", "0.88 - 3.16", "2.04"))


def _vs(rid, name, variant, item, page, rows, notes=(), errata=()):
    return ValueSet(rid, name, variant, "PCU", s5(item, page, "5.4.2"),
                    tuple(RangeValue(k, lab, r, m) for k, lab, r, m in rows if m is not None), notes=notes,
                    errata=errata)


_MISSING = "'-' implies insufficient sample size: no PCU is printed (E5-07)."
PCU_T52 = {
    "undivided": _vs("R5-03a", "PCU values, undivided roads (Table 5.2)", "undivided", "Table 5.2", 5,
                     [(k, lab, r, m) for k, lab, r, m, _, _ in _T52], (_MISSING,), ("E5-07",)),
    "divided": _vs("R5-03b", "PCU values, divided roads (Table 5.2)", "divided", "Table 5.2", 5,
                   [(k, lab, r, m) for k, lab, _, _, r, m in _T52]),
}
# Table 5.3 (p. 5-6) by road width: (range, median) per type; None median = '-'
_T53 = {
    TWO: {"TW": ("0.10 - 0.31", "0.20"), "AUTO": ("0.33 - 2.65", "0.73"), "CAR": ("1.00", "1.00"),
          "BUS": ("1.79 - 6.50", "3.77"), "MB": ("1.36 - 3.11", "1.80"), "LCV": ("2.10 - 3.49", "2.30"),
          "TAT": ("2.70 - 4.81", "3.70"), "MAT": ("-", None), "TT": ("-", "4.50"), "CYCLE": ("0.34 - 0.50", "0.39"),
          "CYR": ("1.80", None)},
    FOUR: {"TW": ("0.11 - 0.33", "0.20"), "AUTO": ("0.39 - 1.66", "0.80"), "CAR": ("1.00", "1.00"),
           "BUS": ("1.62 - 5.90", "4.58"), "MB": ("1.08 - 3.94", "2.10"), "LCV": ("2.10 - 3.60", "2.30"),
           "TAT": ("2.70 - 5.68", "3.80"), "MAT": ("3.61 - 7.91", "5.10"), "TT": ("3.38 - 7.43", "5.38"),
           "CYCLE": ("0.34 - 0.50", "0.39"), "CYR": ("1.39 - 3.16", "2.04")},
    SIX: {"TW": ("0.10 - 0.71", "0.21"), "AUTO": ("0.36 - 2.68", "0.83"), "CAR": ("1.00", "1.00"),
          "BUS": ("1.58 - 5.90", "4.60"), "MB": ("1.02 - 3.53", "2.16"), "LCV": ("2.10 - 3.60", "2.30"),
          "TAT": ("2.70 - 7.58", "3.90"), "MAT": ("3.52 - 9.50", "5.90"), "TT": ("3.73 - 6.39", "5.47"),
          "CYCLE": ("0.30 - 0.80", "0.46"), "CYR": ("1.52 - 2.62", "2.04")},
    EIGHT: {"TW": ("0.10 - 0.56", "0.24"), "AUTO": ("0.41 - 1.30", "0.96"), "CAR": ("1.00", "1.00"),
            "BUS": ("1.56 - 5.90", "4.60"), "MB": ("1.08 - 2.98", "2.16"), "LCV": ("2.10 - 3.60", "2.38"),
            "TAT": ("2.70 - 7.50", "3.90"), "MAT": ("4.11 - 9.50", "5.90"), "TT": ("3.85 - 7.31", "5.88"),
            "CYCLE": ("-", None), "CYR": ("-", None)},
    TEN: {"TW": ("0.11 - 0.41", "0.24"), "AUTO": ("0.44 - 1.73", "0.96"), "CAR": ("1.00", "1.00"),
          "BUS": ("2.47 - 5.90", "4.60"), "MB": ("1.47 - 2.98", "2.61"), "LCV": ("2.10 - 3.60", "2.38"),
          "TAT": ("2.70 - 7.50", "3.90"), "MAT": ("4.53 - 9.90", "5.90"), "TT": ("-", None), "CYCLE": ("-", None),
          "CYR": ("-", None)},
}
_LABELS = {k: lab for k, lab, *_ in _T52}
PCU_T53 = {t: _vs(f"R5-04{chr(97 + i)}", f"PCU values, {t.replace('_', ' ').lower()} (Table 5.3)", t, "Table 5.3", 6,
                  [(k, _LABELS[k], r, m) for k, (r, m) in _T53[t].items()], (_MISSING,),
                  ("E5-07",) + (("E5-06",) if t == TWO else ()))
           for i, t in enumerate(ROAD_TYPES)}


def _se(rid, eq, variant, printed, coefs, inv_n):
    return LinearModel(rid, f"Stream equivalency factor Se, {variant} roads", eq, variant, printed, "Se", "PCU/veh",
                       "1", tuple(LinearTerm(f"p_{k}", c) for k, c in coefs) + (LinearTerm("1/N", inv_n),),
                       s5(eq.replace("Eq", "Equation"), 7, "5.4.3"),
                       notes=("p: proportion (fraction) of the group: LCV = LCV + mini bus; HV = TAT + MAT + TT; "
                              "NMT = bicycle + cycle rickshaw. N: total volume in vehicles per hour.",),
                       errata=("E5-01",))


SE = {
    "divided": _se("R5-05", "Eq 5.2", "divided", "Se = 1 - 0.77*PTW - 0.28*PAuto + 0.53*PLCV + 2.60*PBus + 1.83*PHV "
                                                 "- 0.66*PNMT + 12.71*(1/N)",
                   (("TW", "-0.77"), ("AUTO", "-0.28"), ("LCV", "0.53"), ("BUS", "2.60"), ("HV", "1.83"),
                    ("NMT", "-0.66")), "12.71"),
    "undivided": _se("R5-06", "Eq 5.3", "undivided", "Se = 1 - 0.85*PTW - 0.31*PAuto + 0.60*PLCV + 3.09*PBus + "
                                                     "1.06*PHV - 1.30*PNMT - 1.29*(1/N)",
                     (("TW", "-0.85"), ("AUTO", "-0.31"), ("LCV", "0.60"), ("BUS", "3.09"), ("HV", "1.06"),
                      ("NMT", "-1.30")), "-1.29"),
}
SE_GROUP_RULE = Rule("R5-07", "PLCV = ... LCV and Mini buses; P HV = ... TAT, MAT and TT; PNMT = ... Bicycle and Cycle "
                              "rickshaw", "Se groups: LCV+MB, TAT+MAT+TT, bicycle+cycle rickshaw; cars carry no term.",
                     s5("Section 5.4.3", 9, "5.4.3"))

# Table 5.4 (p. 5-12): capacity, lane capacity, DSV; per direction for divided (values in brackets)
_T54 = ((TWO, "2400", "1200", "1680", "PCU/h (both directions)"), (FOUR, "2700", "1350", "1890", "PCU/h/direction"),
        (SIX, "4200", "1400", "2940", "PCU/h/direction"), (EIGHT, "6800", "1700", "4760", "PCU/h/direction"),
        (TEN, "10000", "2000", "7000", "PCU/h/direction"))
CAPACITY = {t: Coefficient(f"R5-08{chr(97 + i)}", f"Base capacity, {t.replace('_', ' ').lower()}", c, u,
                           s5("Table 5.4", 12, "5.4.4")) for i, (t, c, _, _, u) in enumerate(_T54)}
LANE_CAPACITY = {t: Coefficient(f"R5-09{chr(97 + i)}", f"Lane capacity, {t.replace('_', ' ').lower()}", lc, "PCU/h/lane",
                                s5("Table 5.4", 12, "5.4.4")) for i, (t, _, lc, _, _) in enumerate(_T54)}
DSV = {t: Coefficient(f"R5-10{chr(97 + i)}", f"Design service volume (LOS C), {t.replace('_', ' ').lower()}", d, u,
                      s5("Table 5.4", 12, "5.4.4"), errata=("E5-02",)) for i, (t, _, _, d, u) in enumerate(_T54)}
LANES_PER_DIRECTION = {FOUR: 2, SIX: 2 + 1, EIGHT: 2 + 2, TEN: 2 + 2 + 1}
WIDE_ROAD_RULE = Rule("R5-11", "the capacity values proposed for the above class of roads i.e. eight lane and ten lane "
                               "divided urban roads are applicable for similar site conditions",
                      "Eight/ten-lane capacities apply where signal spacing is about 1-3 km.",
                      s5("Section 5.4.4", 12, "5.4.4"))
OPERATING_SPEED_MODEL = LinearModel("R5-12", "Lane capacity from operating speed", "Eq 5.4", "divided base sections",
                                    "CLane = 20.11*VOperating Speed + 210.8", "CLane", "PCU/h/lane", "210.8",
                                    (LinearTerm("V_op", "20.11"),), s5("Equation 5.4", 12, "5.4.5"),
                                    notes=("Operating speed = 85th percentile free speed of cars; base divided sections "
                                           "only.",), errata=("E5-04",))
OPERATING_SPEED_RANGE = (Coefficient("R5-13a", "Lowest operating speed of Eq 5.4", "40", "km/h",
                                     s5("Section 5.4.5", 12, "5.4.5"), errata=("E5-04",)),
                         Coefficient("R5-13b", "Highest operating speed of Eq 5.4", "80", "km/h",
                                     s5("Section 5.4.5", 12, "5.4.5"), errata=("E5-04",)),
                         Coefficient("R5-13c", "Lowest operating speed in Table 5.5", "55", "km/h",
                                     s5("Table 5.5", 12, "5.4.5"), errata=("E5-04",)),
                         Coefficient("R5-13d", "Highest operating speed in Table 5.5", "75", "km/h",
                                     s5("Table 5.5", 12, "5.4.5"), errata=("E5-04",)))


def _b(rows):
    return tuple(Band(*r) for r in rows)


LOS_VC = {
    "undivided": BandTable("R5-14", "LOS by v/c, two-lane undivided (Table 5.6)", "v/c", s5("Table 5.6", 14, "5.4.6"),
                           _b((("A", "< 0.35", None, 0.35, None, False), ("B", "0.36 - 0.55", 0.36, 0.55, None, None),
                               ("C", "0.56 - 0.70", 0.56, 0.70, None, None), ("D", "0.71 - 0.85", 0.71, 0.85, None, None),
                               ("E", "0.86 - 1.00", 0.86, 1.00, None, None), ("F", "> 1.00", 1.00, None, False, None))),
                           errata=("E5-03",)),
    "divided": BandTable("R5-15", "LOS by v/c, multilane divided (Table 5.7)", "v/c", s5("Table 5.7", 14, "5.4.6"),
                         _b((("A", "< 0.15", None, 0.15, None, False), ("B", "0.15 - 0.45", 0.15, 0.45, None, None),
                             ("C", "0.46 - 0.75", 0.46, 0.75, None, None), ("D", "0.76 - 0.85", 0.76, 0.85, None, None),
                             ("E", "0.86 - 1.00", 0.86, 1.00, None, None), ("F", "> 1.00", 1.00, None, False, None))),
                         errata=("E5-03",)),
}
# Percentage of free-flow speed: bands stored in ascending order (F first); a lower % is a worse LOS
LOS_FFS = {
    "undivided": BandTable("R5-16", "LOS by percentage of free-flow speed, two-lane undivided (Table 5.6)", "% of FFS",
                           s5("Table 5.6", 14, "5.4.6"),
                           _b((("F", "<6", None, 6.0, None, False), ("E", "11 - 6", 6.0, 11.0, None, None),
                               ("D", "20 - 12", 12.0, 20.0, None, None), ("C", "54 - 21", 21.0, 54.0, None, None),
                               ("B", "88 - 55", 55.0, 88.0, None, None), ("A", "> 89", 89.0, None, False, None))),
                           notes=("Bands listed from F to A (ascending % of FFS).",), errata=("E5-03",)),
    "divided": BandTable("R5-17", "LOS by percentage of free-flow speed, multilane divided (Table 5.7)", "% of FFS",
                         s5("Table 5.7", 14, "5.4.6"),
                         _b((("F", "< 22", None, 22.0, None, False), ("E", "40 - 22", 22.0, 40.0, None, None),
                             ("D", "58 - 41", 41.0, 58.0, None, None), ("C", "75 - 59", 59.0, 75.0, None, None),
                             ("B", "83 - 76", 76.0, 83.0, None, None), ("A", "> 84", 84.0, None, False, None))),
                         notes=("Bands listed from F to A (ascending % of FFS).",), errata=("E5-03",)),
}
ADJUSTMENT_RULE = Rule("R5-18", "C = C0 * FOP * FBS * FAC", "Capacity with side friction = base capacity x parking x bus "
                                                           "stop x access point factors (Eq 5.5).",
                       s5("Equation 5.5", 16, "5.4.7"))


def _ftable(rid, name, unit, item, page, section, rows, errata=()):
    bands = _b(tuple(r[:6] for r in rows))
    return BandTable(rid, name, unit, s5(item, page, section), bands, columns=("factor",),
                     cells={(r[0], "factor"): r[6] for r in rows}, errata=errata)


FACTORS = {
    "parking_length": _ftable("R5-19", "On-street parking factor by length of road occupied (Table 5.9)",
                              "% of segment length", "Table 5.9", 16, "5.4.7.1",
                              (("Low", "< 25", None, 25.0, None, False, "0.70"),
                               ("Medium", "25 - 50", 25.0, 50.0, None, None, "0.65"),
                               ("Severe", "> 50", 50.0, None, False, None, "0.40")), ("E5-05",)),
    "parking_manoeuvres": _ftable("R5-20", "On-street parking factor by manoeuvres (Table 5.10)",
                                  "manoeuvres/km/h", "Table 5.10", 16, "5.4.7.1",
                                  (("Low", "≤ 500", None, 500.0, None, True, "0.65"),
                                   ("High", "> 500", 500.0, None, False, None, "0.40")), ("E5-05",)),
    "kerbside": _ftable("R5-21", "Kerbside bus stop factor (Table 5.11)", "buses/h", "Table 5.11", 17, "5.4.7.2",
                        (("Low", "≤30", None, 30.0, None, True, "0.80"), ("High", ">30", 30.0, None, False, None, "0.60"))),
    "bus_bay": _ftable("R5-22", "Bus bay factor (Table 5.11)", "buses/h", "Table 5.11", 17, "5.4.7.2",
                       (("Low", "≤30", None, 30.0, None, True, "0.90"), ("High", ">30", 30.0, None, False, None, "0.80"))),
    "access": _ftable("R5-23", "Access point factor (Table 5.12)", "vehicles entering and leaving per hour", "Table 5.12",
                      17, "5.4.7.3", (("Low", "< 200", None, 200.0, None, False, "0.90"),
                                      ("Medium", "200 - 500", 200.0, 500.0, None, None, "0.80"),
                                      ("High", "> 500", 500.0, None, False, None, "0.70"))),
}
PARKING_USE_RULE = Rule("R5-24", "Adjustment factors suggested in Table 5.8 are to be used when long term parking is "
                                 "observed ..., whereas the adjustment factors suggested in Table 5.9 are to be used "
                                 "when short term parking is observed", "Long-term parking: factor by length occupied "
                                                                        "(Table 5.9); short-term parking: factor by "
                                                                        "manoeuvres (Table 5.10).",
                        s5("Section 5.4.7.1", 17, "5.4.7.1"), errata=("E5-05",))
PCU_TABLE_RULE = Rule("R5-25", "The analyst can select median PCU values from Table 5.2 for divided and undivided roads "
                               "for planning purposes and median PCU values from Table 5.3 for evaluation of existing "
                               "conditions", "Planning: Table 5.2 medians; evaluation of existing roads: Table 5.3 "
                                             "medians for the road width.", s5("Section 5.4.2", 5, "5.4.2"))
GROWTH_RULE = Rule("R5-26", "Projected traffic at end of 5 years = 1971*(1+0.06)5", "Projected flow = flow x (1 + growth "
                                                                                    "rate)^years.",
                   s5("Example 5.5.3", 22, "5.5"))

COEFFICIENTS = (*CAPACITY.values(), *LANE_CAPACITY.values(), *DSV.values(), *OPERATING_SPEED_RANGE)
RULES = (SCOPE, BASE_SECTION, SE_GROUP_RULE, WIDE_ROAD_RULE, ADJUSTMENT_RULE, PARKING_USE_RULE, PCU_TABLE_RULE,
         GROWTH_RULE)
VALUE_SETS = (*PCU_T52.values(), *PCU_T53.values())
MODELS = (*SE.values(), OPERATING_SPEED_MODEL)
GRIDS = ()
BAND_TABLES = (*LOS_VC.values(), *LOS_FFS.values(), *FACTORS.values())
