"""Indo-HCM 2017 Chapter 2: Single Lane, Intermediate Lane and Two Lane Interurban Roads. Every value as printed,
with source (R2-nn). Problems are in ch02_errata.py (E2-nn); nothing here is corrected."""

from __future__ import annotations

from indo_hcm.core.sources import SourceRef, ref
from indo_hcm.refdata.schema import Band, BandTable, Coefficient, GridTable, LinearModel, LinearTerm, Rule

TWO, INTERMEDIATE, SINGLE = "TWO_LANE", "INTERMEDIATE_LANE", "SINGLE_LANE"
ROAD_TYPES = (TWO, INTERMEDIATE, SINGLE)
MOTORISED = ("SC", "BC", "TW", "AUTO", "BUS", "LCV", "TAT", "MAT", "TT")
NMT = ("CY", "CYR", "ADV")
CLASSES = MOTORISED + NMT


def s2(item, page, section=None, note=None):
    return ref(2, item, page, section, note)


SCOPE = Rule("R2-01", "This chapter provides the methodology for determination of capacity of single lane, intermediate "
                      "and two lane roads. It also provides a procedure to determine the Level of Service (LOS) on "
                      "intermediate and two lane roads.",
             "Two-way undivided interurban roads: two-lane (7.0 m), intermediate (5.5-6.0 m), single-lane (3.75 m).",
             s2("Section 2.5", 5, "2.5"))
BASE = Rule("R2-02", "The carriageway width should be 7.0 m with a minimum of 1.0 m soft shoulder ... intermediate lane "
                     "... 5.5 m ... single lane roads ... 3.75 m with soft shoulder of 1.0 m. The section should be "
                     "straight and level.", "Base: 7.0 / 5.5 / 3.75 m carriageway, 1.0 m soft shoulder, straight and "
                                            "level, no friction.", s2("Section 2.4", 4, "2.4"))

# Table 2.4 (p. 2-11): low, high, median for single lane (SL) and intermediate/two-lane (TL); '-' = not printed
_T24 = {"SC": ("1.00", "1.00", "1.00", "1.00", "1.00", "1.00"), "BC": ("1.00", "1.90", "1.60", "1.13", "2.50", "1.60"),
        "TW": ("0.20", "0.60", "0.25", "0.20", "0.50", "0.30"), "AUTO": ("1.10", "2.00", "1.20", "1.10", "2.00", "1.20"),
        "BUS": ("2.50", "6.50", "4.50", "2.80", "4.80", "4.50"), "LCV": ("1.65", "4.50", "2.70", "2.0", "5.00", "3.00"),
        "TAT": ("2.50", "6.80", "4.80", "3.0", "5.50", "5.00"), "MAT": ("4.1", "10.20", "5.00", "4.6", "11.60", "6.00"),
        "TT": ("3.0", "8.50", "7.00", "5.0", "8.00", "7.00"), "CY": ("-", "-", "0.40", "-", "-", "0.40"),
        "CYR": ("-", "-", "2.10", "-", "-", "2.50"), "ADV": ("-", "-", "10.20", "-", "-", "11.5")}
PCU_COLUMNS = ("SL_low", "SL_high", "SL_median", "TL_low", "TL_high", "TL_median")
PCU = GridTable("R2-03", "PCU range and median (Table 2.4)", "PCU", s2("Table 2.4", 11, "2.7"), CLASSES, PCU_COLUMNS,
                {(k, c): v for k, vals in _T24.items() for c, v in zip(PCU_COLUMNS, vals)},
                column_labels_as_printed={"SL_low": "Single Lane Roads Range (lower)", "SL_high": "Single Lane Roads "
                                          "Range (upper)", "SL_median": "Single Lane Roads Median",
                                          "TL_low": "Intermediate and Two-lane Roads Range (lower)",
                                          "TL_high": "Intermediate and Two-lane Roads Range (upper)",
                                          "TL_median": "Intermediate and Two-lane Roads Median"},
                notes=("NMT have a single printed value (no range). Mini bus (Table 2.2) has no PCU (E2-14).",))
# Table 2.5 (p. 2-12): observed composition range a (lower) and b (higher), %
_T25 = {"SC": ("2", "25", "6", "30"), "BC": ("5", "9", "5", "16"), "TW": ("28", "61", "17", "64"),
        "AUTO": ("2", "29", "5", "19"), "BUS": ("2", "4", "5", "10"), "LCV": ("2", "13", "2", "18"),
        "TAT": ("1", "8", "5", "20"), "MAT": ("1", "3", "2", "11"), "TT": ("1", "3", "2", "5"),
        "CY": ("2", "8", "2", "5"), "CYR": ("2", "5", "2", "5"), "ADV": ("2", "8", "0", "5")}
COMP_COLUMNS = ("SL_a", "SL_b", "TL_a", "TL_b")
COMPOSITION = GridTable("R2-04", "Observed range of traffic composition (Table 2.5)", "%", s2("Table 2.5", 12, "2.7"),
                        CLASSES, COMP_COLUMNS, {(k, c): v for k, vals in _T25.items() for c, v in zip(COMP_COLUMNS, vals)})
PCU_RULE = Rule("R2-05", "PCU values may be interpolated in a linear manner for any intermediate proportion. PCU value "
                         "for vehicle types increases with increase in their proportion in the traffic stream.",
                "PCU by linear interpolation of the Table 2.4 range over the Table 2.5 composition range (two-wheelers "
                "decreasing, other types increasing); the limit is taken outside the range (Eq 2.24, Example 2.12.1).",
                s2("Section 2.7", 11, "2.7"), errata=("E2-05", "E2-06"))


def _se(rid, eq, variant, printed, coefs, inv_n):
    return LinearModel(rid, f"Stream equivalency factor Se, {variant}", eq, variant, printed, "Se", "PCU/veh", "1",
                       tuple(LinearTerm(f"p_{k}", c) for k, c in coefs) + (LinearTerm("1/N", inv_n),),
                       s2(eq.replace("Eq", "Equation"), 13, "2.8"),
                       notes=("p: proportion of the type (fraction); N: total flow in veh/h. NMT are not in the model "
                              "(Sec. 2.8).",), errata=("E2-13",))


SE = {SINGLE: _se("R2-06", "Eq 2.6", "single lane roads",
                  "Se = 1 + 0.01 PBC - 0.38 P2W - 0.29 PAuto + 0.231 PLCV + 1.18 PBUS + 0.770 PTAT + 2.26 PTT "
                  "- 7.72 (1/N)", (("BC", "0.01"), ("TW", "-0.38"), ("AUTO", "-0.29"), ("LCV", "0.231"),
                                   ("BUS", "1.18"), ("TAT", "0.770"), ("TT", "2.26")), "-7.72"),
      TWO: _se("R2-07", "Eq 2.7", "intermediate and two lane roads",
               "Se = 1 + 0.150 PBC - 0.702 P2W + 0.204 PAuto + 1.770 PLCV + 5.075 PBUS + 3.550 PTAT + 4.598 PTT "
               "+ 5.414 PMAT - 1.239 (1/N)", (("BC", "0.150"), ("TW", "-0.702"), ("AUTO", "0.204"), ("LCV", "1.770"),
                                              ("BUS", "5.075"), ("TAT", "3.550"), ("TT", "4.598"), ("MAT", "5.414")),
               "-1.239")}
SE[INTERMEDIATE] = SE[TWO]
NMT_RULE = Rule("R2-08", "PCU values for the NMT presented in Table 2.4 (earlier) can be directly used to account for "
                         "their proportion in the traffic stream.", "NMT are added with their Table 2.4 PCU when Se "
                                                                    "is used.", s2("Section 2.8", 14, "2.8"))


def _cap(rid, eq, variant, printed, const, coef, var, page, section):
    return LinearModel(rid, f"Capacity, {variant}", eq, variant, printed, "C", "PCU/h (two-way)", const,
                       (LinearTerm(var, coef),), s2(eq.replace("Eq", "Equation"), page, section))


BASE_CAPACITY = {TWO: _cap("R2-09", "Eq 2.10", "two lane base", "Base Capacity of Two Lane = 394 + 34 * VOS", "394",
                           "34", "VOS", 15, "2.9.2"),
                 INTERMEDIATE: _cap("R2-10", "Eq 2.11", "intermediate lane base",
                                    "Base Capacity of Intermediate Lane = 830 + 16.4 * VOS", "830", "16.4", "VOS", 16,
                                    "2.9.3"),
                 SINGLE: _cap("R2-11", "Eq 2.12", "single lane base", "Base Capacity of Single Lane = 187 + 12.4 * VOS",
                              "187", "12.4", "VOS", 16, "2.9.4")}
HILL_SPEED = LinearModel("R2-12", "Operating speed on hill roads", "Eq 2.13", "two lane hill roads",
                         "Operating Speed=70.6-1.84*Gradient (%)-0.026*Curvature (degrees/km)", "VOS", "km/h", "70.6",
                         (LinearTerm("GR", "-1.84"), LinearTerm("CU", "-0.026")), s2("Equation 2.13", 18, "2.10.4"),
                         notes=("Mountainous and steep terrain, gradients 2-7 %, curvature above 200 deg/km.",),
                         errata=("E2-12",))
HILL_CAPACITY = _cap("R2-13", "Eq 2.14", "two lane hill roads", "Capacity=23.6*Operating speed(km/h)+167", "167", "23.6",
                     "VOS", 18, "2.10.4")
HILL_RANGE = (Coefficient("R2-14a", "Lowest gradient of Eq 2.13", "2", "%", s2("Section 2.10.4", 18, "2.10.4")),
              Coefficient("R2-14b", "Highest gradient of Eq 2.13", "7", "%", s2("Section 2.10.4", 18, "2.10.4")),
              Coefficient("R2-14c", "Curvature above which Eq 2.13 applies", "200", "deg/km",
                          s2("Section 2.10.4", 18, "2.10.4")))
VOS_IRI = {TWO: LinearModel("R2-15", "Operating speed from roughness, two lane", "Eq 2.15", "two lane",
                            "VOS=104 - 6.8 * IRI", "VOS", "km/h", "104", (LinearTerm("IRI", "-6.8"),),
                            s2("Equation 2.15", 19, "2.10.5")),
           INTERMEDIATE: LinearModel("R2-16", "Operating speed from roughness, intermediate lane", "Eq 2.16",
                                     "intermediate lane", "VOS=91 - 6.7 * IRI", "VOS", "km/h", "91",
                                     (LinearTerm("IRI", "-6.7"),), s2("Equation 2.16", 19, "2.10.5"))}
CAP_IRI = {(TWO, True): _cap("R2-17", "Eq 2.17", "two lane with paved shoulder", "Capacity = 5082 - 275*IRI", "5082",
                             "-275", "IRI", 19, "2.10.5"),
           (TWO, False): _cap("R2-18", "Eq 2.18", "two lane without paved shoulder", "Capacity = 3677 - 203*IRI",
                              "3677", "-203", "IRI", 19, "2.10.5"),
           (INTERMEDIATE, False): _cap("R2-19", "Eq 2.19", "intermediate lane", "Capacity = 2956 - 199*IRI", "2956",
                                       "-199", "IRI", 19, "2.10.5"),
           (SINGLE, False): _cap("R2-20", "Eq 2.20", "single lane", "Capacity = 945 - 25*IRI", "945", "-25", "IRI", 19,
                                 "2.10.5")}


def _ftable(rid, name, unit, item, page, section, pairs, errata=("E2-03", "E2-04")):
    cols = tuple(x for x, _ in pairs)
    return GridTable(rid, name, unit, s2(item, page, section), ("factor",), cols,
                     {("factor", x): f for x, f in pairs}, errata=errata)


WIDTH = {TWO: _ftable("R2-21", "Carriageway width factor fw, two lane (Table 2.6)", "m", "Table 2.6", 17, "2.10.1",
                      (("6.50", "0.86"), ("6.80", "0.95"), ("7.0", "1.0"), ("7.20", "1.05"), ("7.50", "1.14"))),
         INTERMEDIATE: _ftable("R2-22", "Carriageway width factor fw, intermediate lane (Table 2.6)", "m", "Table 2.6",
                               17, "2.10.1", (("5.50", "1.00"), ("5.60", "1.03"), ("5.80", "1.09"), ("6.00", "1.15"))),
         SINGLE: _ftable("R2-23", "Carriageway width factor fw, single lane (Table 2.6)", "m", "Table 2.6", 17,
                         "2.10.1", (("3.50", "0.76"), ("3.75", "1.00"), ("4.00", "1.24"), ("4.20", "1.43")))}
SHOULDER = _ftable("R2-24", "Paved shoulder factor fps, two lane (Table 2.7)", "m", "Table 2.7", 17, "2.10.2",
                   (("0.00", "1.00"), ("0.50", "1.11"), ("0.75", "1.17"), ("1.00", "1.22"), ("1.50", "1.33"),
                    ("2.00", "1.44")))
SPLIT = _ftable("R2-25", "Directional split factor fds (Table 2.8)", "% in the heavier direction", "Table 2.8", 17,
                "2.10.3", (("50", "1.00"), ("60", "0.967"), ("70", "0.935"), ("80", "0.902"), ("90", "0.869"),
                           ("100", "0.836")))
FACTOR_RULE = Rule("R2-26", "This section presents the adjustment factors to be applied on the base capacity.",
                   "Adjusted capacity = base capacity x fw x fps x fds (D2-3).", s2("Section 2.10", 16, "2.10"),
                   errata=("E2-03",))

NF_MODEL = LinearModel("R2-27", "Number of followers", "Exec. Summary Eq 5", "two lane and intermediate lane",
                       "NF = 1.1742 * Q^0.9306", "NF", "PCU/h", "0", (LinearTerm("Q^0.9306", "1.1742"),),
                       SourceRef(chapter=2, item="Executive Summary Equation 5 (cited as Equation 2.23)",
                                 manual_page="xi", pdf_page=11, section="2.11.2",
                                 note="Sec. 2.11.2 prints CG = 74.8 Q^-0.45 under the NF definition (E2-02)."),
                       notes=("Q = two-way traffic volume (PCU/h).",), errata=("E2-02",))
NF_EXPONENT = Coefficient("R2-28", "Exponent of Q in the follower equation", "0.9306", "-",
                          SourceRef(chapter=2, item="Executive Summary Equation 5", manual_page="xi", pdf_page=11,
                                    section="2.11.2"), errata=("E2-02",))


def _b(rows):
    return tuple(Band(*r) for r in rows)


LOS_NFPC = BandTable("R2-29", "LOS by NFPC (Table 2.9)", "NFPC", s2("Table 2.9", 23, "2.11"),
                     _b((("A", "≤ 0.15", None, 0.15, None, True), ("B", "0.15-0.25", 0.15, 0.25, None, None),
                         ("C", "0.26-0.40", 0.26, 0.40, None, None), ("D", "0.41-0.55", 0.41, 0.55, None, None),
                         ("E", "0.56-0.70", 0.56, 0.70, None, None), ("F", "> 0.71", 0.71, None, False, None))),
                     errata=("E2-07",))
LOS_VC_TWO = BandTable("R2-30", "v/c ranges, intermediate and two lane (Table 2.9)", "v/c", s2("Table 2.9", 23, "2.11"),
                       _b((("A", "≤ 0.25", None, 0.25, None, True), ("B", "0.26 - 0.45", 0.26, 0.45, None, None),
                           ("C", "0.46 - 0.60", 0.46, 0.60, None, None), ("D", "0.61 - 0.75", 0.61, 0.75, None, None),
                           ("E", "0.76 - 1", 0.76, 1.0, None, None), ("F", "> 1", 1.0, None, False, None))),
                       errata=("E2-07",))
LOS_DAILY = BandTable("R2-31", "Service volume for two lane roads (Table 2.9)", "PCU/day", s2("Table 2.9", 23, "2.11"),
                      _b((("A", "< 7500", None, 7500.0, None, False), ("B", "7500 - 13500", 7500.0, 13500.0, None, None),
                          ("C", "13500 - 17500", 13500.0, 17500.0, None, None),
                          ("D", "17500 - 23000", 17500.0, 23000.0, None, None),
                          ("E", "23000 - 30000", 23000.0, 30000.0, None, None),
                          ("F", "> 30000", 30000.0, None, False, None))), errata=("E2-07",))
UPGRADE_DSV = Coefficient("R2-32", "Recommended DSV for upgradation of two lane to four lane divided (LOS B)", "10500",
                          "PCU/day", s2("Table 2.9", 23, "2.11"))
LOS_VC_SINGLE = BandTable("R2-33", "LOS by v/c, single lane (Table 2.10)", "v/c", s2("Table 2.10", 23, "2.11"),
                          _b((("A", "≤ 0.15", None, 0.15, None, True), ("B", "0.16 - 0.30", 0.16, 0.30, None, None),
                              ("C", "0.31 - 0.50", 0.31, 0.50, None, None), ("D", "0.51 - 0.80", 0.51, 0.80, None, None),
                              ("E", "0.81 - 1.00", 0.81, 1.00, None, None), ("F", "> 1.00", 1.00, None, False, None))),
                          errata=("E2-07",))
LOS_RULE = Rule("R2-34", "LOS is determined based on the parameter called Number of Followers as Percent of Capacity "
                         "(NFPC) in the case of two lane and intermediate lane roads whereas it is derived based on "
                         "volume - capacity ratio in the case of single lane roads.",
                "LOS: NFPC for two/intermediate lane (Table 2.9); v/c for single lane (Table 2.10).",
                s2("Section 2.6", 5, "2.6"))

COEFFICIENTS = (*HILL_RANGE, NF_EXPONENT, UPGRADE_DSV)
RULES = (SCOPE, BASE, PCU_RULE, NMT_RULE, FACTOR_RULE, LOS_RULE)
VALUE_SETS = ()
MODELS = (SE[SINGLE], SE[TWO], *BASE_CAPACITY.values(), HILL_SPEED, HILL_CAPACITY, *VOS_IRI.values(),
          *CAP_IRI.values(), NF_MODEL)
GRIDS = (PCU, COMPOSITION, *WIDTH.values(), SHOULDER, SPLIT)
BAND_TABLES = (LOS_NFPC, LOS_VC_TWO, LOS_DAILY, LOS_VC_SINGLE)
