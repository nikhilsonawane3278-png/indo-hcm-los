"""Indo-HCM 2017 Chapter 3: Multilane Divided Interurban Highways. Every value as printed, with source.

Ids R3-nn. Nothing here is corrected; problems are in ch03_errata.py (E3-nn). The engine reads this
module only through ch03_registry.
"""

from __future__ import annotations

from indo_hcm.core.sources import ref
from indo_hcm.refdata.schema import (
    Band,
    BandTable,
    Coefficient,
    GridTable,
    LinearModel,
    LinearTerm,
    RangeValue,
    Rule,
    ValueSet,
)

FOUR = "FOUR_LANE_DIVIDED"
SIX = "SIX_LANE_DIVIDED"
VARIANTS = (FOUR, SIX)
CLASSES = ("SC", "BC", "TW", "AUTO", "LCV", "TAT", "MAT", "BUS", "TT")  # Table 3.4 rows (MB, NMT excluded)


def s3(item, page, section=None, note=None):
    return ref(3, item, page, section, note)


# --------------------------------------------------------------------------- base conditions (Sec. 3.3, p. 3-5)
_BASE = (
    ("a", "Plain and level terrain"),
    ("b", "No horizontal curvature or vertical gradient"),
    ("c", "Traffic lanes 3.5 m wide"),
    ("d", "Minimum 1.5 m wide paved shoulders, followed by unpaved shoulders/crash barriers"),
    ("e", "Minimum of 2.5 m wide median"),
    ("f", "No pavement defects ... Roughness, in terms of International Roughness Index (IRI), is less than "
          "2.7 m/km."),
    ("g", "No direct access points"),
    ("h", "No side friction in terms of public transport stops, bus bays and truck lay-byes coupled with absence "
          "of significant pedestrian activity or slow-moving vehicles"),
    ("i", "No work zone activity at or near the section."),
    ("j", "No incidents or crashes at the time of observation at or near the section."),
)
BASE_CONDITIONS = tuple(Rule(f"R3-01{k}", t, t.split(" ...")[0].rstrip("."), s3("Section 3.3", 5, "3.3"))
                        for k, t in _BASE)

SCOPE = (
    Rule("R3-02a", "The scope of the chapter includes capacity and LOS analysis for four lane and six lane divided "
                   "interurban highways present in plain and rolling terrains in India.",
         "Four-lane and six-lane divided highways in plain or rolling terrain only.", s3("Section 3.1.1", 1, "3.1.1")),
    Rule("R3-02b", "bicycles, cycle rickshaws and animal drawn vehicles are excluded from capacity and LOS analysis "
                   "in this chapter.", "Non-motorised vehicles are excluded.", s3("Section 3.1.1", 1, "3.1.1")),
    Rule("R3-02c", "multilane divided interurban highway segments which are have median openings that are spaced at "
                   "least 1 (one) km apart, and moreover, there are no major access roads",
         "Uninterrupted segments: median openings at least 1 km apart, no major access roads.",
         s3("Section 3.1", 1, "3.1")),
)

# --------------------------------------------------------------------------- Table 3.4 PCU (p. 3-12)
_T34 = (  # key, label, four range, four median, six range, six median
    ("SC", "Standard Car (SC)", "-", "1.00", "-", "1.00"),
    ("BC", "Big Car (BC)", "1.4 - 1.5", "1.45", "1.4 - 1.6", "1.50"),
    ("TW", "Motorized Two-Wheeler (TW)", "0.3 - 0.5", "0.40", "0.3 - 0.4", "0.35"),
    ("AUTO", "Auto-rickshaw (AUTO)", "1.1 - 1.3", "1.20", "1.2 - 1.4", "1.40"),
    ("LCV", "Light Commercial Vehicles (LCV)", "2.7 - 3.3", "3.10", "3.0 - 3.6", "3.40"),
    ("TAT", "Two / Three Axle Trucks (TAT)", "3.5 - 4.6", "4.40", "4.3 - 5.5", "5.00"),
    ("MAT", "Multi-Axle Trucks (MAT)", "6.3 - 7.0", "6.60", "8.1 - 9.6", "8.60"),
    ("BUS", "Bus (B)", "4.4 - 5.3", "5.00", "4.3 - 5.6", "5.10"),
    ("TT", "Tractors including Trailers (TT)", "3.9 -7.0", "6.20", "4.5 - 6.6", "6.30"),
)
PCU = {
    FOUR: ValueSet("R3-03a", "PCU values, four lane divided (Table 3.4, median)", FOUR, "PCU",
                   s3("Table 3.4", 12, "3.6"), tuple(RangeValue(k, lab, r4, m4) for k, lab, r4, m4, _, _ in _T34),
                   notes=("The median is given 'for ready adoption in the field' (Sec. 3.6).",)),
    SIX: ValueSet("R3-03b", "PCU values, six lane divided (Table 3.4, median)", SIX, "PCU",
                  s3("Table 3.4", 12, "3.6"), tuple(RangeValue(k, lab, r6, m6) for k, lab, _, _, r6, m6 in _T34)),
}

# --------------------------------------------------------------------------- Table 3.5 proportions (p. 3-12)
_T35 = {"SC": ("8", "40", "9", "48"), "BC": ("6", "37", "10", "44"), "TW": ("4", "38", "9", "24"),
        "AUTO": ("2", "15", "1", "11"), "LCV": ("4", "33", "10", "29"), "TAT": ("2", "27", "1", "23"),
        "MAT": ("1", "10", "1", "27"), "BUS": ("1", "15", "1", "8"), "TT": ("1", "3", "1", "3")}
PROPORTIONS = GridTable(
    "R3-04", "Range of traffic proportion of different vehicle types (Table 3.5)", "%", s3("Table 3.5", 12, "3.6"),
    rows=CLASSES, columns=("FOUR_a", "FOUR_b", "SIX_a", "SIX_b"),
    cells={(k, c): v for k, vals in _T35.items() for c, v in zip(("FOUR_a", "FOUR_b", "SIX_a", "SIX_b"), vals)},
    notes=("Observed lower (a) and upper (b) limits; a yardstick for choosing a PCU from the Table 3.4 range.",))


# --------------------------------------------------------------------------- Eq 3.7 / 3.8 stream equivalency (p. 3-13)
def _se(rid, eq, variant, printed, coefs, inv_n):
    terms = tuple(LinearTerm(f"p_{k}", c) for k, c in coefs) + (LinearTerm("1/N", inv_n),)
    return LinearModel(rid, f"Stream equivalency factor Se, {variant.replace('_', ' ').lower()}", eq, variant,
                       printed, "Se", "PCU/veh", "1", terms, s3(eq.replace("Eq", "Equation"), 13, "3.7"),
                       notes=("p_i: proportion of vehicle type i in the stream (fraction); N: traffic volume "
                              "(Sec. 3.5.4 legend: 'in the period of analysis T'). No TT term.",),
                       errata=("E3-03", "E3-08"))


SE = {
    FOUR: _se("R3-05", "Eq 3.7", FOUR, "Se = 1 + 0.6pBC - 1.5pTW + 2.6pLCV + 3.6pTAT + 6.4pMAT + 1.2pAuto + 4.8pBUS "
              "+ 59.8 (1/N)", (("BC", "0.6"), ("TW", "-1.5"), ("LCV", "2.6"), ("TAT", "3.6"), ("MAT", "6.4"),
                               ("AUTO", "1.2"), ("BUS", "4.8")), "59.8"),
    SIX: _se("R3-06", "Eq 3.8", SIX, "Se = 1 + 0.7pBC - 2.1pTW + 3.3pLCV + 4.8pTAT + 7.5pMAT + 1.2pAuto + 5.0pBus "
             "+ 64.7 (1/N)", (("BC", "0.7"), ("TW", "-2.1"), ("LCV", "3.3"), ("TAT", "4.8"), ("MAT", "7.5"),
                              ("AUTO", "1.2"), ("BUS", "5.0")), "64.7"),
}
TT_RULE = Rule("R3-07", "if the above vehicle type constitutes only a very small proportion of the total traffic, say "
                        "less than 2 %, their effect on the equivalent hourly flow can be ignored. However, in case of "
                        "the share of TT is significant on any highway segment, then their effect may be considered "
                        "by utilizing their PCU factors given in Table 3.4.",
               "TT below 2 % of the stream: ignored in Se; otherwise TT is converted with its Table 3.4 PCU.",
               s3("Section 3.7", 13, "3.7"), errata=("E3-08",))
TT_THRESHOLD = Coefficient("R3-07a", "TT share below which its effect is ignored", "2", "%", s3("Section 3.7", 13, "3.7"))

# --------------------------------------------------------------------------- Eq 3.9 / 3.10 base capacity (p. 3-14)
CAPACITY = {
    FOUR: LinearModel("R3-08", "Base capacity from operating speed, four lane", "Eq 3.9", FOUR,
                      "C = 30 * VOS + 1540", "C", "PCU/h/direction", "1540", (LinearTerm("VOS", "30"),),
                      s3("Equation 3.9", 14, "3.8")),
    SIX: LinearModel("R3-09", "Base capacity from operating speed, six lane", "Eq 3.10", SIX,
                     "C = 43 * VOS + 2490", "C", "PCU/h/direction", "2490", (LinearTerm("VOS", "43"),),
                     s3("Equation 3.10", 14, "3.8")),
}
VOS_RANGE = (Coefficient("R3-10a", "Lowest operating speed for Eq 3.9/3.10", "70", "km/h", s3("Section 3.8", 14, "3.8")),
             Coefficient("R3-10b", "Highest operating speed for Eq 3.9/3.10", "100", "km/h",
                         s3("Section 3.8", 14, "3.8"),
                         notes="'one can use the equations 3.9 and 3.10 for capacity corresponding to any Operating "
                               "Speed between 70 Kmph and 100 Kmph.'"))
TABLE_3_6 = GridTable(
    "R3-11", "Base capacity values for varying operating speed (Table 3.6)", "PCU/h/direction",
    s3("Table 3.6", 14, "3.8"), rows=("70", "80", "90", "100"), columns=(FOUR, SIX),
    cells={("70", FOUR): "3640", ("80", FOUR): "3940", ("90", FOUR): "4240", ("100", FOUR): "4540",
           ("70", SIX): "5500", ("80", SIX): "5930", ("90", SIX): "6360", ("100", SIX): "6790"},
    notes=("Rows: operating speed (km/h). 'simple linear interpolation can be done' between rows.",))

# --------------------------------------------------------------------------- Eq 3.11 / 3.12 speed adjustment (p. 3-14)
SPEED_ADJ = {
    FOUR: LinearModel("R3-12", "Operating speed adjusted for roughness, gradient and curvature, four lane", "Eq 3.11",
                      FOUR, "VOSadj = VOSbase - 4.7 x IRI - 0.6 x GR - 0.03 x CU", "VOSadj", "km/h", "0",
                      (LinearTerm("VOSbase", "1"), LinearTerm("IRI", "-4.7"), LinearTerm("GR", "-0.6"),
                       LinearTerm("CU", "-0.03")), s3("Equation 3.11", 14, "3.9.1"), errata=("E3-02",)),
    SIX: LinearModel("R3-13", "Operating speed adjusted for roughness, gradient and curvature, six lane", "Eq 3.12",
                     SIX, "VOSadj = VOSbase - 1.2 x IRI - 0.4 x GR - 0.06 x CU", "VOSadj", "km/h", "0",
                     (LinearTerm("VOSbase", "1"), LinearTerm("IRI", "-1.2"), LinearTerm("GR", "-0.4"),
                      LinearTerm("CU", "-0.06")), s3("Equation 3.12", 14, "3.9.1"), errata=("E3-02",)),
}
IRI_THRESHOLD = Coefficient("R3-14", "IRI at or below which no roughness adjustment is required", "2.7", "m/km",
                            s3("Equation 3.11/3.12 legend", 15, "3.9.1"),
                            notes="'IRI = International Roughness Index in m/km (no adjustment required for IRI <= "
                                  "2.7 m/km)'", errata=("E3-02",))

# --------------------------------------------------------------------------- Eq 3.13-3.15 shoulder/median (p. 3-15)
SHOULDER = {
    "FOUR_MEDIAN_WIDE": LinearModel("R3-15", "Adjusted capacity, four lane, median width >= 2.50 m", "Eq 3.13", FOUR,
                                    "Cadj = C + 188 x PSW + 170 x UPSW + 74", "Cadj", "PCU/h/direction", "74",
                                    (LinearTerm("C", "1"), LinearTerm("PSW", "188"), LinearTerm("UPSW", "170")),
                                    s3("Equation 3.13", 15, "3.9.2"), errata=("E3-01",)),
    "FOUR_MEDIAN_NARROW": LinearModel("R3-16", "Adjusted capacity, four lane, median width < 2.50 m", "Eq 3.14", FOUR,
                                      "Cadj = C + 188 x PSW + 170 x UPSW", "Cadj", "PCU/h/direction", "0",
                                      (LinearTerm("C", "1"), LinearTerm("PSW", "188"), LinearTerm("UPSW", "170")),
                                      s3("Equation 3.14", 15, "3.9.2")),
    SIX: LinearModel("R3-17", "Adjusted capacity, six lane", "Eq 3.15", SIX, "Cadj = C + 153 x PSW + 64 x UPSW",
                     "Cadj", "PCU/h/direction", "0",
                     (LinearTerm("C", "1"), LinearTerm("PSW", "153"), LinearTerm("UPSW", "64")),
                     s3("Equation 3.15", 15, "3.9.2")),
}
BASE_PAVED_SHOULDER = Coefficient("R3-18", "Base paved shoulder width in PSW", "1.5", "m",
                                  s3("Equation 3.13-3.15 legend", 15, "3.9.2"),
                                  notes="'PSW = Difference between the actual width and base width of the paved "
                                        "shoulder in m i.e. Actual Width - 1.5 m'")
MEDIAN_THRESHOLD = Coefficient("R3-19", "Median width separating Eq 3.13 from Eq 3.14", "2.50", "m",
                               s3("Equation 3.13/3.14", 15, "3.9.2"))


# --------------------------------------------------------------------------- Tables 3.8 / 3.9 LOS (p. 3-17)
def _bands(rows):
    return tuple(Band(*r) for r in rows)


LOS_DENSITY = {
    FOUR: BandTable("R3-20", "LOS by density, four lane divided (Table 3.8)", "PCU/km/direction",
                    s3("Table 3.8", 17, "3.10"), _bands((
                        ("A", "≤ 18", None, 18.0, None, True), ("B", "19 - 27", 19.0, 27.0, None, None),
                        ("C", "28 - 45", 28.0, 45.0, None, None), ("D", "46 - 64", 46.0, 64.0, None, None),
                        ("E", "65 - 90", 65.0, 90.0, None, None), ("F", "> 90", 90.0, None, False, None))),
                    errata=("E3-07",)),
    SIX: BandTable("R3-22", "LOS by density, six lane divided (Table 3.9)", "PCU/km/direction",
                   s3("Table 3.9", 17, "3.10"), _bands((
                       ("A", "≤ 27", None, 27.0, None, True), ("B", "28 - 41", 28.0, 41.0, None, None),
                       ("C", "42 - 68", 42.0, 68.0, None, None), ("D", "69 - 95", 69.0, 95.0, None, None),
                       ("E", "96 - 136", 96.0, 136.0, None, None), ("F", "> 136", 136.0, None, False, None))),
                   errata=("E3-07",)),
}
_VC = (("A", "0.00 - 0.20", 0.0, 0.20, None, None), ("B", "0.21 - 0.30", 0.21, 0.30, None, None),
       ("C", "0.31 - 0.50", 0.31, 0.50, None, None), ("D", "0.51 - 0.70", 0.51, 0.70, None, None),
       ("E", "0.71 - 1.00", 0.71, 1.00, None, None), ("F", "> 1.00", 1.00, None, False, None))
LOS_VC = {
    FOUR: BandTable("R3-21", "LOS by v/c, four lane divided (Table 3.8)", "v/c", s3("Table 3.8", 17, "3.10"),
                    _bands(_VC), errata=("E3-07",)),
    SIX: BandTable("R3-23", "LOS by v/c, six lane divided (Table 3.9)", "v/c", s3("Table 3.9", 17, "3.10"),
                   _bands(_VC), errata=("E3-07",)),
}
DENSITY_PREFERRED = Rule("R3-24", "For the determination of LOS of any type of multilane divided highway, it is "
                                  "recommended that density shall be computed from traffic flow and SMS observed "
                                  "during the peak hour.",
                         "Density (Q/SMS) is the LOS measure; v/c is a check (Sec. 3.5.8 Step 6, Sec. 3.10).",
                         s3("Section 3.10", 17, "3.10"))
DENSITY_EQ = Rule("R3-25", "Q=K×V Equation 3.16", "Density K = Q / V (flow PCU/h/direction over SMS km/h).",
                  s3("Equation 3.16", 17, "3.10"))
DDHV_RULE = Rule("R3-26", "v = DDHV = AADT x K x D", "Directional design hourly volume from AADT, K and D "
                                                     "(Example 3.12.3; Annexure 3C).",
                 s3("Section 3.12.3", 23, "3.12.3"))

COEFFICIENTS = (TT_THRESHOLD, *VOS_RANGE, IRI_THRESHOLD, BASE_PAVED_SHOULDER, MEDIAN_THRESHOLD)
RULES = (*BASE_CONDITIONS, *SCOPE, TT_RULE, DENSITY_PREFERRED, DENSITY_EQ, DDHV_RULE)
VALUE_SETS = tuple(PCU.values())
MODELS = (*SE.values(), *CAPACITY.values(), *SPEED_ADJ.values(), *SHOULDER.values())
GRIDS = (PROPORTIONS, TABLE_3_6)
BAND_TABLES = (*LOS_DENSITY.values(), *LOS_VC.values())
