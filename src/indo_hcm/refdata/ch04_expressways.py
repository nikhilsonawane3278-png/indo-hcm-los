"""Indo-HCM 2017 Chapter 4: Interurban and Urban Expressways. Every value as printed, with source (R4-nn).
Problems are in ch04_errata.py (E4-nn); nothing here is corrected."""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.schema import Band, BandTable, Coefficient, LinearModel, LinearTerm, RangeValue, Rule, ValueSet

INTERURBAN, URBAN = "INTERURBAN", "URBAN"
LEVEL, UP, DOWN = "level", "upgrade_3_5", "downgrade_3_5"
CLASSES = ("SC", "BC", "TW", "AUTO", "LCV", "BUS", "TAT", "MAT")


def s4(item, page, section=None, note=None):
    return ref(4, item, page, section, note)


_BASE = ("Minimum lane width of 3.5 m", "Minimum left-shoulder lateral clearance of 1.8 m",
         "Minimum median lateral clearance of 0.5 m", "Two or more lanes in one direction", "No direct access point",
         "No pavement defects that can adversely affect the traffic operations",
         "No roadside friction ... no pedestrian movement or any form of Non-Motorized Traffic",
         "Level terrain, with grades not more than 2 percent", "Radius of curve should not be less than 2000 meters")
BASE_CONDITIONS = tuple(Rule(f"R4-01{chr(97 + i)}", t, t, s4("Section 4.3", 4, "4.3")) for i, t in enumerate(_BASE))
SCOPE = Rule("R4-02", "this manual covers only the determination of capacity and LOS of mid-block sections of the "
                      "expressway segments whereas the diverging and merging ramps of the expressways are beyond the "
                      "purview of this manual.", "Basic (mid-block) expressway segments only; no ramps or weaving.",
             s4("Section 4.4", 6, "4.4"))

# Table 4.2 (p. 4-7) and the lane-capacity rule (Sec. 4.5.2.1, pp. 4-7/4-8)
BASE_CAPACITY = (
    Coefficient("R4-03a", "Capacity, four-lane divided interurban expressway", "5000", "PCU/h/direction",
                s4("Table 4.2", 7, "4.5.2.1")),
    Coefficient("R4-03b", "Capacity, six-lane divided interurban expressway", "7500", "PCU/h/direction",
                s4("Table 4.2", 7, "4.5.2.1")),
    Coefficient("R4-03c", "Capacity, eight-lane divided urban expressway", "9200", "PCU/h/direction",
                s4("Table 4.2", 7, "4.5.2.1")),
    Coefficient("R4-04a", "Capacity per lane, interurban expressway", "2500", "PCU/h/lane", s4("Table 4.2", 7, "4.5.2.1")),
    Coefficient("R4-04b", "Capacity per lane, urban expressway", "2300", "PCU/h/lane", s4("Table 4.2", 7, "4.5.2.1")),
)
LANE_RULE = Rule("R4-05", "In the event of capacity values are not available in the manual for the carriageway width "
                          "under study ...; it can be calculated from lane capacity.",
                 "Carriageways not in Table 4.2: capacity = lane capacity x lanes per direction.",
                 s4("Section 4.5.2.1", 7, "4.5.2.1"), errata=("E4-04",))
# Grade (Sec. 4.5.2.2, p. 4-8; Table 4.6, p. 4-12)
GRADE = (
    Coefficient("R4-06a", "Capacity reduction on up gradients up to 3.5 %", "30", "%", s4("Section 4.5.2.2", 8, "4.5.2.2")),
    Coefficient("R4-06b", "Capacity reduction on down gradients up to 3.5 %", "3", "%", s4("Section 4.5.2.2", 8, "4.5.2.2"),
                errata=("E4-03",)),
    Coefficient("R4-07a", "Capacity, six-lane interurban, downgrade (-3.5 %)", "7370", "PCU/h/direction",
                s4("Table 4.6", 12, "4.6.2"), errata=("E4-03",)),
    Coefficient("R4-07b", "Capacity, six-lane interurban, upgrade (+3.5 %)", "5245", "PCU/h/direction",
                s4("Table 4.6", 12, "4.6.2")),
)

# Table 4.4 PCU (p. 4-9): range and median; '-' = prohibited on interurban expressways
_T44 = (("SC", "Standard Cars (SC)", "-", "1.0", "-", "1.0"), ("BC", "Big Cars (BC)", "1.2 - 1.8", "1.5", "1.3 -1.7", "1.5"),
        ("TW", "Two Wheelers", None, None, "0.2 - 0.6", "0.4"),
        ("AUTO", "Auto rickshaws", None, None, "0.8 - 1.3", "1.0"),
        ("LCV", "Light Commercial Vehicles (LCV)", "2.1 - 4.2", "3.2", "1.9 - 5.5", "3.2"),
        ("BUS", "Bus (B)", "3.9 - 6.1", "5.0", "3.2 - 6.0", "5.0"),
        ("TAT", "Two / Three Axle Commercial Vehicles (TAT)", "3.9 - 6.5", "5.2", "3.9 - 6.5", "5.2"),
        ("MAT", "Multi Axle Truck Vehicles (MAT)", "4.0 - 7.0", "5.5", "4.0 - 7.2", "5.6"))
PCU = {
    INTERURBAN: ValueSet("R4-08a", "PCU values, interurban expressways (Table 4.4)", INTERURBAN, "PCU",
                         s4("Table 4.4", 9, "4.5.3.1"),
                         tuple(RangeValue(k, lab, r, m) for k, lab, r, m, _, _ in _T44 if m is not None),
                         notes=("'-' (two-wheelers, auto rickshaws): prohibited on interurban expressways.",)),
    URBAN: ValueSet("R4-08b", "PCU values, urban expressways (Table 4.4)", URBAN, "PCU", s4("Table 4.4", 9, "4.5.3.1"),
                    tuple(RangeValue(k, lab, r, m) for k, lab, _, _, r, m in _T44)),
}
PCU_RULE = Rule("R4-09", "The upper limit of PCU values should be used under low flow conditions i.e. V/C ratio less "
                         "than 0.3. The lower limit of PCU should be used at higher flow conditions i.e. V/C ratio "
                         "between 0.7 to 0.9. In the case of intervening flow ranges i.e. V/C Ratio between 0.3 to 0.7, "
                         "the median value should be used",
                "PCU by v/c: upper limit below 0.3, median 0.3-0.7, lower limit 0.7-0.9.", s4("Section 4.5.3.1", 9,
                                                                                              "4.5.3.1"),
                errata=("E4-06",))
PCU_VC_LIMITS = (Coefficient("R4-09a", "v/c below which the upper PCU limit applies", "0.3", "-",
                             s4("Section 4.5.3.1", 9, "4.5.3.1")),
                 Coefficient("R4-09b", "v/c from which the lower PCU limit applies", "0.7", "-",
                             s4("Section 4.5.3.1", 9, "4.5.3.1")),
                 Coefficient("R4-09c", "v/c up to which the lower PCU limit applies", "0.9", "-",
                             s4("Section 4.5.3.1", 9, "4.5.3.1")))


def _se(rid, eq, variant, printed, coefs, inv_n):
    return LinearModel(rid, f"Stream equivalency factor Se, {variant}", eq, variant, printed, "Se", "PCU/veh", "1",
                       tuple(LinearTerm(f"p_{k}", c) for k, c in coefs) + (LinearTerm("1/n", inv_n),),
                       s4(eq.replace("Eq", "Equation"), 10, "4.5.3.1"),
                       notes=("p: proportion of the class (fraction); n: total flow in vehicles per hour.",),
                       errata=("E4-05",))


SE = {
    (INTERURBAN, LEVEL): _se("R4-10", "Eq 4.8", "interurban level section",
                             "Se = 1 + 0.42 pBC + 1.91 pLCV + 4.45 pBUS + 4.95 pTAT + 5.62 pMAT - 84 (1/n)",
                             (("BC", "0.42"), ("LCV", "1.91"), ("BUS", "4.45"), ("TAT", "4.95"), ("MAT", "5.62")), "-84"),
    (INTERURBAN, UP): _se("R4-11", "Eq 4.9", "interurban upgrade (+3.5 %)",
                          "Se = 1 + 0.56 pBC + 1.43 pLCV + 5.17 pBUS + 3.32 pTAT + 3.95 pMAT + 50.65 (1/n)",
                          (("BC", "0.56"), ("LCV", "1.43"), ("BUS", "5.17"), ("TAT", "3.32"), ("MAT", "3.95")), "50.65"),
    (INTERURBAN, DOWN): _se("R4-12", "Eq 4.10", "interurban downgrade (-3.5 %)",
                            "Se = 1 + 0.89 pBC + 1.38 pLCV + 3.72 pBUS + 3.58 pTAT + 3.68 pMAT + 12.89 (1/n)",
                            (("BC", "0.89"), ("LCV", "1.38"), ("BUS", "3.72"), ("TAT", "3.58"), ("MAT", "3.68")),
                            "12.89"),
    (URBAN, LEVEL): _se("R4-13", "Eq 4.11", "urban expressway",
                        "Se = 1 + 0.86 p2W - 0.67 pAUTO + 0.30 pBC + 0.80 pLCV + 4.65 pBUS + 3.25 pTAT + 3.75 pMAT "
                        "+ 37.15 (1/n)", (("TW", "0.86"), ("AUTO", "-0.67"), ("BC", "0.30"), ("LCV", "0.80"),
                                          ("BUS", "4.65"), ("TAT", "3.25"), ("MAT", "3.75")), "37.15"),
}


def _bands(rows):
    return tuple(Band(*r) for r in rows)


def _density(rid, table, page, a, rows, f_lower):
    return BandTable(rid, f"LOS by density ({table})", "PCU/km/direction", s4(table, page, "4.7"), _bands(
        (("A", f"< {a}", None, float(a), None, False), *rows, ("F", f"> {f_lower} (Annexure 4F)", float(f_lower), None,
                                                                False, None))),
        notes=("Row F is not printed; Annexure 4F (p. 4-33) defines F as breakdown when demand exceeds capacity. "
               "The software classes values above the printed E row as F (E4-02).",), errata=("E4-01", "E4-02"))


def _vc(rid, table, page, c_up, d_low):
    return BandTable(rid, f"LOS by v/c ({table})", "v/c", s4(table, page, "4.7"), _bands((
        ("A", "< 0.25", None, 0.25, None, False), ("B", "0.26 - 0.50", 0.26, 0.50, None, None),
        ("C", f"0.51 - {c_up}", 0.51, float(c_up), None, None), ("D", f"{d_low} - 0.93", float(d_low), 0.93, None, None),
        ("E", "0.94 - 1.00", 0.94, 1.00, None, None), ("F", "> 1.00 (Annexure 4F)", 1.00, None, False, None))),
        notes=("Row F from Annexure 4F (demand exceeds capacity), not printed in the table (E4-02).",),
        errata=("E4-01", "E4-02"))


LOS = {
    "T4.7": (_density("R4-14", "Table 4.7", 13, 15, (("B", "16 - 30", 16.0, 30.0, None, None),
                                                     ("C", "31 - 50", 31.0, 50.0, None, None),
                                                     ("D", "51 - 75", 51.0, 75.0, None, None),
                                                     ("E", "76 - 95", 76.0, 95.0, None, None)), 95),
             _vc("R4-15", "Table 4.7", 13, "0.70", "0.71")),
    "T4.8": (_density("R4-16", "Table 4.8", 13, 22, (("B", "23 - 47", 23.0, 47.0, None, None),
                                                     ("C", "48 - 78", 48.0, 78.0, None, None),
                                                     ("D", "79 - 126", 79.0, 126.0, None, None),
                                                     ("E", "127 - 154", 127.0, 154.0, None, None)), 154),
             _vc("R4-17", "Table 4.8", 13, "0.75", "0.76")),
    "T4.9": (_density("R4-18", "Table 4.9", 14, 30, (("B", "31 – 62", 31.0, 62.0, None, None),
                                                     ("C", "63 – 103", 63.0, 103.0, None, None),
                                                     ("D", "104 – 167", 104.0, 167.0, None, None),
                                                     ("E", "168 – 204", 168.0, 204.0, None, None)), 204),
             _vc("R4-19", "Table 4.9", 14, "0.75", "0.76")),
}
OTHER_WIDTH_RULE = Rule("R4-20", "In case the carriageway varies from those given in this manual, it is recommended that "
                                 "v/c ratio may be used as measure in place of traffic density",
                        "Carriageways other than 4/6-lane interurban and 8-lane urban: LOS from v/c.",
                        s4("Section 4.7", 13, "4.7"), errata=("E4-07",))
DENSITY_RULE = Rule("R4-21", "For expressways, density is considered as a measure of effectiveness",
                    "Density (flow / space mean speed) is the LOS measure.", s4("Section 4.7", 13, "4.7"))
DHV = Rule("R4-22", "DHV= K*AADT Equation 4.16; DDHV=D* DHV Equation 4.17",
           "DDHV = AADT x K x D (Eq 4.1, 4.16, 4.17).", s4("Equation 4.16/4.17", 14, "4.8.1"))
DEFAULTS = (Coefficient("R4-23a", "Default free-flow speed, interurban", "100", "km/h", s4("Table 4.10", 14, "4.8.1")),
            Coefficient("R4-23b", "Default free-flow speed, urban", "80", "km/h", s4("Table 4.10", 14, "4.8.1")))
LANES_RULE = Rule("R4-24", "Number of lanes required = (6467/2500) = 2.58 say 3 lanes in each direction (as Number of "
                           "lanes cannot be in fraction)", "Design: required capacity = V / (v/c of target LOS); lanes = "
                                                           "next whole number of required capacity / lane capacity.",
                  s4("Section 4.9.2", 18, "4.9.2"))

COEFFICIENTS = (*BASE_CAPACITY, *GRADE, *PCU_VC_LIMITS, *DEFAULTS)
RULES = (*BASE_CONDITIONS, SCOPE, LANE_RULE, PCU_RULE, OTHER_WIDTH_RULE, DENSITY_RULE, DHV, LANES_RULE)
VALUE_SETS = tuple(PCU.values())
MODELS = tuple(SE.values())
GRIDS = ()
BAND_TABLES = tuple(t for pair in LOS.values() for t in pair)
