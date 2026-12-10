"""Indo-HCM 2017 Chapter 7: Roundabouts. Every value as printed, with source (R7-nn).
Problems are in ch07_errata.py (E7-nn); nothing here is corrected."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.schema import Band, BandTable, Coefficient, GridTable, Rule

CLASSES = ("TW", "AUTO", "SC", "BC", "LCV", "HV", "CY", "CYR", "ADV")
DIAMETER_BANDS = ("20-30", "30-40", "40-50", "50-70")
ARMS = (1, 2, 2 + 1, 2 + 2)


def s7(item, page, section=None, note=None):
    return ref(7, item, page, section, note)


SCOPE = Rule("R7-01", "This chapter presents concepts and procedures for the estimation of capacity and LOS of multilane "
                      "roundabouts of diameter of 20 m to 70 m with two lane approach roads having mixed traffic flow "
                      "conditions", "Four-arm multilane roundabouts, central-island diameter 20-70 m, two-lane "
                                    "approaches.", s7("Section 7.3.5", 7, "7.3.5"))
DIAMETER_LIMITS = (Coefficient("R7-02a", "Smallest diameter covered (exclusive)", "20", "m", s7("Table 7.4", 10, "7.5.2.3")),
                   Coefficient("R7-02b", "Largest diameter covered", "70", "m", s7("Table 7.4", 10, "7.5.2.3")))
_BAND_EDGES = {"20-30": ("20", "30"), "30-40": ("30", "40"), "40-50": ("40", "50"), "50-70": ("50", "70")}
DIAMETER = BandTable("R7-03", "Diameter ranges (Tables 7.4-7.6)", "m", s7("Table 7.4", 10, "7.5.2.3"),
                     tuple(Band(k, f"{lo} < D ≤ {hi}", float(lo), float(hi), False, True)
                           for k, (lo, hi) in _BAND_EDGES.items()))

# Table 7.4 (p. 7-10), checked against the page image: one value spans all diameters for TW, Auto, SC, BC, ADV
_T74 = {"20-30": ("0.32", "0.83", "1.00", "1.40", "1.88", "3.65", "0.18", "1.12", "4.0"),
        "30-40": ("0.32", "0.83", "1.00", "1.40", "1.65", "3.45", "0.21", "1.31", "4.0"),
        "40-50": ("0.32", "0.83", "1.00", "1.40", "1.53", "3.20", "0.25", "1.56", "4.0"),
        "50-70": ("0.32", "0.83", "1.00", "1.40", "1.46", "3.05", "0.28", "1.74", "4.0")}
PCU = GridTable("R7-04", "Suggested PCU by diameter (Table 7.4)", "PCU", s7("Table 7.4", 10, "7.5.2.3"),
                DIAMETER_BANDS, CLASSES, {(d, c): v for d, vals in _T74.items() for c, v in zip(CLASSES, vals)},
                notes=("Heavy vehicles = buses, two/three-axle and multi-axle trucks combined (footnote 1). LCV "
                       "includes mini buses (Table 7.3).",))
# Table 7.5 (p. 7-11) and Table 7.6 (p. 7-12)
GAPS_T75 = GridTable("R7-05", "Critical gap and follow-up time (Table 7.5)", "s", s7("Table 7.5", 11, "7.5.3"),
                     DIAMETER_BANDS, ("Tc", "Tf"),
                     {("20-30", "Tc"): "2.00", ("20-30", "Tf"): "1.50", ("30-40", "Tc"): "1.90",
                      ("30-40", "Tf"): "1.40", ("40-50", "Tc"): "1.65", ("40-50", "Tf"): "1.25",
                      ("50-70", "Tc"): "1.60", ("50-70", "Tf"): "1.20"}, errata=("E7-01",))
MODEL_T76 = GridTable("R7-06", "Entry capacity models (Table 7.6)", "-", s7("Table 7.6", 12, "7.6"), DIAMETER_BANDS,
                      ("Tc", "Tf", "A", "B"),
                      {("20-30", "Tc"): "2.01", ("20-30", "Tf"): "1.51", ("20-30", "A"): "2384",
                       ("20-30", "B"): "0.00035", ("30-40", "Tc"): "1.87", ("30-40", "Tf"): "1.40",
                       ("30-40", "A"): "2571", ("30-40", "B"): "0.00032", ("40-50", "Tc"): "1.65",
                       ("40-50", "Tf"): "1.24", ("40-50", "A"): "2903", ("40-50", "B"): "0.00029",
                       ("50-70", "Tc"): "1.61", ("50-70", "Tf"): "1.21", ("50-70", "A"): "2975",
                       ("50-70", "B"): "0.00028"}, errata=("E7-01", "E7-02"))
FOLLOW_UP_RULE = Rule("R7-07", "follow-up time is to be considered as 0.75 times the Critical Gap.",
                      "Tf = 0.75 Tc (for field-measured critical gaps).", s7("Section 7.5.3.2", 11, "7.5.3.2"))
FOLLOW_UP_RATIO = Coefficient("R7-07a", "Follow-up time / critical gap", "0.75", "-", s7("Section 7.5.3.2", 11, "7.5.3.2"))
ENTRY_CAPACITY = Rule("R7-08", "C = A * Exp (-B*Qc) Equation 7.1; A =3600/Tf Equation 7.2; B= (Tc - 0.5*Tf )/ 3600 "
                               "Equation 7.3", "Entry capacity C = A exp(-B Qc), A = 3600/Tf, B = (Tc - 0.5 Tf)/3600; "
                                               "Qc in PCU/h.", s7("Equation 7.1-7.3", 12, "7.6"))
SECONDS_PER_HOUR = Coefficient("R7-08a", "Seconds per hour in Eq 7.2/7.3", "3600", "s/h", s7("Equation 7.2", 12, "7.6"))
HALF = Coefficient("R7-08b", "Factor on Tf in Eq 7.3", "0.5", "-", s7("Equation 7.3", 12, "7.6"))
ROUNDABOUT_CAPACITY = Rule("R7-09", "Roundabout capacity is defined as the maximum of the summation of entry capacity of "
                                    "one arm and the entry flow of the other three arms",
                           "Cr = max over arms i of (C_i + sum of Qe of the other arms).",
                           s7("Table 7.12", 16, "7.8.1"))
DELAY = Rule("R7-10", "y= 0.8*e0.001x Equation 7.4; y= Vehicular Delay in seconds. x= Total Approach Traffic Flow in "
                      "Veh/h.", "Average delay y = 0.8 exp(0.001 x), x = total approach flow (veh/h).",
             s7("Equation 7.4", 13, "7.7"), errata=("E7-04",))
DELAY_COEF = (Coefficient("R7-10a", "Delay model multiplier", "0.8", "s", s7("Equation 7.4", 13, "7.7")),
              Coefficient("R7-10b", "Delay model exponent per veh/h", "0.001", "h/veh", s7("Equation 7.4", 13, "7.7")))
LOS = BandTable("R7-11", "LOS by average delay (Table 7.7)", "s/veh", s7("Table 7.7", 13, "7.7"), (
    Band("A", "<5", None, 5.0, None, False), Band("B", "6 ≤ d < 15", 6.0, 15.0, True, False),
    Band("C", "16 ≤ d < 20", 16.0, 20.0, True, False), Band("D", "21 ≤ d < 35", 21.0, 35.0, True, False),
    Band("E", "36 ≤ d < 65", 36.0, 65.0, True, False), Band("F", "> 65", 65.0, None, False, None)), errata=("E7-03",))
VC_F_RULE = Rule("R7-12", "If the volume to capacity v/c ratio of a lane exceeds 1.0, regardless of the delay, the LOS "
                          "of the roundabout is defined as LOS- F.", "Any entry with v/c > 1.0: roundabout LOS F.",
                 s7("Section 7.7", 13, "7.7"), errata=("E7-05",))

COEFFICIENTS = (*DIAMETER_LIMITS, FOLLOW_UP_RATIO, SECONDS_PER_HOUR, HALF, *DELAY_COEF)
RULES = (SCOPE, FOLLOW_UP_RULE, ENTRY_CAPACITY, ROUNDABOUT_CAPACITY, DELAY, VC_F_RULE)
VALUE_SETS = ()
MODELS = ()
GRIDS = (PCU, GAPS_T75, MODEL_T76)
BAND_TABLES = (DIAMETER, LOS)
