"""Indo-HCM 2017, Chapter 6: Signalized Intersections. Reference data.

Every value below was re-checked against the page images of the manual
(PDF pages 224-262) on 2026-12-10; see docs/VERIFICATION_ch06.md.

Rules:
* Values are as printed. Nothing is corrected here; known problems are
  registered in ``errata.py`` and cited by id on the affected entry.
* Calculation functions must read values from this module (through the
  registry), never type them in.
"""

from __future__ import annotations

from indo_hcm.core.sources import ch6
from indo_hcm.refdata.schema import (
    Band,
    BandTable,
    Coefficient,
    EquationRecord,
    LookupTable,
    MovementCombination,
    PCUEntry,
    Piece,
    PiecewiseLinear,
    Rule,
    Variable,
    VehicleClass,
)

CHAPTER = 6
TITLE = "Signalized Intersections"

# ---------------------------------------------------------------------------
# R6-01  Table 6.2 Vehicle types (p. 6-6)
# ---------------------------------------------------------------------------
VEHICLE_TYPES = LookupTable(
    id="R6-01",
    name="Vehicle types",
    source=ch6("Table 6.2", 6, section="6.5.3.1"),
    entries=(
        VehicleClass("TW", 1, "Two Wheelers", "TW",
                     "Motorized Two Wheelers including Bikes and Scooters", "motorized"),
        VehicleClass("AUTO", 2, "Motorized Auto rickshaws (Three and Four Wheeled Rickshaws including electric rickshaws)",
                     "Auto", "All Motorized Auto Rickshaws", "motorized"),
        VehicleClass("CAR", 3, "Small /Standard Cars / Big Cars / Vans", "C",
                     "All Cars and Vans including Sports Utility Vehicles", "motorized"),
        VehicleClass("LCV", 4, "Light Commercial Vehicles", "LCV",
                     "Commercial Pick Up Vans and Mini Trucks (up to Gross Vehicle Weight of 7.0 tonnes)", "motorized"),
        VehicleClass("HCV", 5, "Heavy Commercial Vehicles", "HCV",
                     "All Heavy Goods Vehicles", "motorized"),
        VehicleClass("BUS", 6, "Buses", "Bus", "Transport Vehicles", "motorized"),
        VehicleClass("CY", 7, "Cycles", "CY", "Slow Moving Vehicles (SMV)", "non-motorized"),
        VehicleClass("CY_RICK", 8, "Cycle Rickshaws", "CY RICK", "Slow Moving Vehicles (SMV)", "non-motorized"),
        VehicleClass("ADV", 9, "Hand/ Animal Drawn Vehicles", "ADV", "Slow Moving Vehicles (SMV)", "non-motorized"),
    ),
    notes=(
        "# Quantum of electric or e- rickshaws is insignificant in all the candidate intersections",
        "$ Multi Axle Trucks are insignificant in all the urban intersections and hence combined together "
        "with Two / Three Axle Trucks and considered as 'Heavy Goods Vehicles' in this chapter.",
        "Big cars are not differentiated from standard cars (Sec. 6.5.3.1, p. 6-7).",
    ),
)

# ---------------------------------------------------------------------------
# R6-02  Table 6.3 PCU values (p. 6-7)
# ---------------------------------------------------------------------------
PCU = LookupTable(
    id="R6-02",
    name="Passenger Car Unit Values for Signalized Intersection",
    source=ch6("Table 6.3", 7, section="6.5.3.1"),
    entries=(
        PCUEntry("TW", "Two Wheelers (TW)", "0.4", "0.16"),
        PCUEntry("AUTO", "Auto Rickshaws (Auto)", "0.5", "0.21"),
        PCUEntry("CAR", "Passenger Cars", "1.0", "Base"),
        PCUEntry("LCV", "Light Commercial Vehicle (LCV)", "1.1", "0.05"),
        PCUEntry("HCV", "All Heavy Goods Vehicles (HCV)", "1.6*", "0.16", "*"),
        PCUEntry("BUS", "Bus*", "1.6*", "0.35", "*"),
        PCUEntry("CY", "Bicycle", "0.3", "0.14"),
        PCUEntry("CY_RICK", "Cycle rickshaw", "1.8", "-**"),
        PCUEntry("ADV", "Hand / Animal Drawn cart", "4.0", "-**"),
    ),
    notes=(
        "* PCU value is valid when proportion of all types of goods vehicles / bus is not more than 15 % "
        "of total traffic volume emerging from an intersection approach.",
        "** Not reported due to insufficient sample size.",
    ),
)

# ---------------------------------------------------------------------------
# R6-03  PCU validity limit (Table 6.3 note, p. 6-7; text p. 6-7)
# ---------------------------------------------------------------------------
PCU_HEAVY_SHARE_LIMIT = Coefficient(
    id="R6-03",
    name="Maximum share of goods vehicles and of buses for Table 6.3 PCU validity",
    printed="15",
    unit="% of approach volume (each)",
    source=ch6("Table 6.3, footnote *", 7, section="6.5.3.1"),
    notes=("Footnote: 'not more than 15 %'; text above the table: 'less than 15% each'. "
           "The two wordings differ only at exactly 15 %; see E6-17."),
    errata=("E6-17",),
)

# ---------------------------------------------------------------------------
# R6-04  Analysis period (Sec. 6.5.4.2, p. 6-9)
# ---------------------------------------------------------------------------
ANALYSIS_PERIOD = Coefficient(
    id="R6-04",
    name="Analysis period T (general value)",
    printed="0.25",
    unit="h",
    source=ch6("Section 6.5.4.2", 9, section="6.5.4.2"),
    notes=("'The analysis period, generally, is 15 minutes, i.e., T = 0.25 h.'",),
)

# ---------------------------------------------------------------------------
# R6-05  Eq. 6.2 Unit base saturation flow (p. 6-9)
# ---------------------------------------------------------------------------
USF0 = PiecewiseLinear(
    id="R6-05",
    name="Unit base saturation flow rate USF0",
    variable="w",
    variable_unit="m",
    result_unit="PCU/h/m",
    source=ch6("Equation 6.2", 9, section="6.6"),
    pieces=(
        Piece(None, 7.0, None, False, "630", "0", "630; for w < 7.0m"),
        Piece(7.0, 10.5, True, True, "1140", "-60", "1140 - 60w; for 7.0 <= w <= 10.5m"),
        Piece(10.5, None, False, None, "500", "0", "500; for w > 10.5m"),
    ),
    notes=(
        "Calibration range of the relation is 7 m to 10.5 m; the relations for w < 7 m and w > 10.5 m "
        "are 'based on the data collected in this study and expert judgment' (p. 6-9).",
    ),
)

USF0_CALIBRATION_RANGE = (
    Coefficient("R6-05a", "USF0 calibration range, lower", "7", "m", ch6("Section 6.6", 9, section="6.6")),
    Coefficient("R6-05b", "USF0 calibration range, upper", "10.5", "m", ch6("Section 6.6", 9, section="6.6")),
)

# ---------------------------------------------------------------------------
# R6-06  Bus blockage constants (Eq. 6.4, Sec. 6.6.1, p. 6-10; Table 6.6, p. 6-12)
# ---------------------------------------------------------------------------
BUS_BLOCKAGE_TIME = Coefficient(
    "R6-06a", "Average blockage time during green, tb", "18", "s",
    ch6("Section 6.6.1", 10, section="6.6.1"),
    notes=("Also printed as tb = 18 in Table 6.6 (p. 6-12) and in Annexure 6G.2 (p. 6-41).",),
)
BUS_BLOCKED_WIDTH = Coefficient(
    "R6-06b", "Average width of road blocked by a stopped bus", "3", "m",
    ch6("Equation 6.4", 10, section="6.6.1"),
    notes=("Appears as the constant 3 in Eq. 6.4; stated in Sec. 6.6.1 and Annexure 6G.2.",),
)
BUS_SECONDS_PER_HOUR = Coefficient(
    "R6-06c", "Seconds per hour in Eq. 6.4", "3600", "s/h", ch6("Equation 6.4", 10, section="6.6.1"),
)
BUS_COUNT_CAP = Coefficient(
    "R6-06d", "Maximum number of stopping buses nB", "200", "buses/h",
    ch6("Equation 6.4 legend", 10, section="6.6.1"),
    notes=("'If there are more than 200 buses per hour, then should be limited to a practical value of 200.'",),
)
BUS_STOP_ZONE = Coefficient(
    "R6-06e", "Distance from stop line within which a bus stop is considered", "75", "m",
    ch6("Section 6.6.1", 10, section="6.6.1"),
    notes=("Also Sec. 6.5.2 (p. 6-6): near-side or far-side stop within 75 m, upstream or downstream.",),
)

# ---------------------------------------------------------------------------
# R6-07  Table 6G.1 Average bus blockage time by land use (p. 6-41)
# ---------------------------------------------------------------------------
BUS_BLOCKAGE_BY_LAND_USE = BandTable(
    id="R6-07",
    name="Average Bus blockage time based on land use type",
    unit_of_bands="",
    source=ch6("Table 6G.1", 41, section="6G.2"),
    bands=(),
    columns=("COMMERCIAL", "EDUCATIONAL", "RESIDENTIAL", "TRANSIT", "RECREATIONAL"),
    cells={
        ("tb", "COMMERCIAL"): "19.44",
        ("tb", "EDUCATIONAL"): "13.00",
        ("tb", "RESIDENTIAL"): "11.73",
        ("tb", "TRANSIT"): "29.08",
        ("tb", "RECREATIONAL"): "16.77",
    },
    column_labels_as_printed={
        "COMMERCIAL": "Commercial / Offices",
        "EDUCATIONAL": "Educational",
        "RESIDENTIAL": "Residential",
        "TRANSIT": "Transit point",
        "RECREATIONAL": "Recreational / Shopping",
    },
    notes=("Unit: seconds. The main method uses tb = 18 s (R6-06a); these are the observed means "
           "by land use from which 18 s was arrived at. Use is an interpretation setting (S11).",),
)

# ---------------------------------------------------------------------------
# R6-08  Right-turn blockage (Eq. 6.5, Sec. 6.6.2, p. 6-10 to 6-11)
# ---------------------------------------------------------------------------
RT_BLOCKED_WIDTH = Coefficient(
    "R6-08a", "Default width occupied by standing right-turn vehicles, wr", "2.5", "m",
    ch6("Section 6.6.2", 10, section="6.6.2"),
    notes=("'In the absence of field observed data, the default value ... may be taken as 2.5 m.'",),
)
RT_MIN_APPROACH_WIDTH = Coefficient(
    "R6-08b", "Minimum approach width for fbr", "7", "m",
    ch6("Section 6.6.2", 11, section="6.6.2"),
    notes=("Main text p. 6-11: 'applicable to approaches which road width of 7 m or more'; "
           "Table 6.6: w >= 7; Annexure 6G.3 (p. 6-41): 'more than 7 m'. Conflict E6-10, setting S9.",),
    errata=("E6-10",),
)
RT_EXCLUSIVE_PHASE_WIDTH_HINT = Coefficient(
    "R6-08c", "Width of road available for the exclusive right turn (Annexure 6G)", "3", "m",
    ch6("Annexure 6G.3", 41, section="6G.3"),
    notes=("Approved setting S10: shown to the user as a suggested value only; never applied automatically.",),
    errata=("E6-06",),
)

# ---------------------------------------------------------------------------
# R6-09  Table 6.5 Adjustment factor for initial surge (p. 6-11)
# ---------------------------------------------------------------------------
_FIS_COLS = ("ANTICIPATION", "FLARE_LOW", "FLARE_HIGH", "BOTH_LOW", "BOTH_HIGH")
_FIS_ROWS = (
    # label, printed, lower, upper, lower_incl, upper_incl, values
    ("<15", "< 15", None, 15.0, None, False, ("1.133", "1.020", "1.047", "1.153", "1.180")),
    ("15-30", "15 - 30", 15.0, 30.0, None, None, ("1.067", "1.010", "1.023", "1.077", "1.090")),
    ("30-45", "30 - 45", 30.0, 45.0, None, None, ("1.044", "1.007", "1.016", "1.051", "1.060")),
    ("45-60", "45 - 60", 45.0, 60.0, None, None, ("1.033", "1.005", "1.012", "1.038", "1.045")),
    ("60-75", "60 - 75", 60.0, 75.0, None, None, ("1.027", "1.004", "1.009", "1.031", "1.036")),
    ("75-90", "75 - 90", 75.0, 90.0, None, None, ("1.022", "1.003", "1.008", "1.026", "1.030")),
    ("90-120", "90 - 120", 90.0, 120.0, None, None, ("1.017", "1.002", "1.006", "1.019", "1.023")),
    (">120", "> 120", 120.0, None, False, None, ("1.000", "1.000", "1.000", "1.000", "1.000")),
)

INITIAL_SURGE = BandTable(
    id="R6-09",
    name="Adjustment Factor for Initial Surge of Vehicles",
    unit_of_bands="s (Green Time of Phase)",
    source=ch6("Table 6.5", 11, section="6.6.3"),
    bands=tuple(Band(r[0], r[1], r[2], r[3], r[4], r[5]) for r in _FIS_ROWS),
    columns=_FIS_COLS,
    cells={(r[0], col): val for r in _FIS_ROWS for col, val in zip(_FIS_COLS, r[6])},
    column_labels_as_printed={
        "ANTICIPATION": "Only Anticipation Effect",
        "FLARE_LOW": "Only Approach Flare Effect, Low (SR=1.15)",
        "FLARE_HIGH": "Only Approach Flare Effect, High (SR=1.35)",
        "BOTH_LOW": "Anticipation and Approach Flare Effect, Low (SR=1.15)",
        "BOTH_HIGH": "Anticipation and Approach Flare Effect, High (SR=1.35)",
    },
    notes=(
        "fis = 1 when no surge flow is observed on the approach.",
        "Shared band edges (15, 30, ..., 120) are printed in two rows; which row applies at an exact "
        "edge is setting S8 (approved: upper band). Row selected by displayed green time (S8 approved).",
    ),
)

SURGE_RATIO_LOW = Coefficient("R6-09a", "Surge ratio, low", "1.15", "-", ch6("Table 6.5", 11, section="6.6.3"))
SURGE_RATIO_HIGH = Coefficient("R6-09b", "Surge ratio, high", "1.35", "-", ch6("Table 6.5", 11, section="6.6.3"))

# ---------------------------------------------------------------------------
# R6-11  Table 6.6 Factor = 1 conditions and requirements (p. 6-12)
# ---------------------------------------------------------------------------
FACTOR_RULES = (
    Rule("R6-11a", "fbb = in any of the following situations: Presence of bus bays; "
         "Buses do not hinder the discharging of vehicles",
         "fbb = 1 with a bus bay, or when stopping buses do not hinder discharge",
         ch6("Table 6.6", 12, section="6.6"), errata=("E6-12",)),
    Rule("R6-11b", "fbr = 1 in any of the following situations: Exclusive right turning lane is present; "
         "No right turning vehicles",
         "fbr = 1 with an exclusive right-turn lane, or with no right-turning vehicles",
         ch6("Table 6.6", 12, section="6.6")),
    Rule("R6-11c", "fis = 1 if initial surge is not present",
         "fis = 1 with no initial surge", ch6("Table 6.6", 12, section="6.6")),
    Rule("R6-11d", "Requirement: fbb <= 1; nB <= 200; tb = 18",
         "Requirements printed for fbb", ch6("Table 6.6", 12, section="6.6")),
    Rule("R6-11e", "Requirement: fbr <= 1; w >= 7",
         "Requirements printed for fbr", ch6("Table 6.6", 12, section="6.6"), errata=("E6-10",)),
    Rule("R6-11f", "Requirement: fis >= 1", "Requirement printed for fis",
         ch6("Table 6.6", 12, section="6.6")),
    Rule("R6-11g", "This factor is to be used only if the stops made by the buses at the intersections hinder "
         "the discharge during green interval of the signal, otherwise the factor is taken as 1. Also in cases "
         "where exclusive bus bays are present, the factor is taken as 1.",
         "Main-text statement of fbb = 1 conditions", ch6("Section 6.6.1", 10, section="6.6.1")),
    Rule("R6-11h", "This factor is to be applied only if exclusive lanes are not present for the exclusive "
         "right turn phase.", "fbr only without an exclusive right-turn lane",
         ch6("Section 6.6.2", 11, section="6.6.2")),
)

# ---------------------------------------------------------------------------
# R6-12  Table 6.4 Movement combinations (p. 6-8)
# ---------------------------------------------------------------------------
MOVEMENT_COMBINATIONS = LookupTable(
    id="R6-12",
    name="Combinations of Movements at Signalized Intersection",
    source=ch6("Table 6.4", 8, section="6.5.4.1"),
    entries=(
        MovementCombination("SHARED_LTR", 1, "Left-turn, Through and Right-turn shared approach operation",
                            1, (("L", "T", "R"),)),
        MovementCombination("EXCL_L__SHARED_TR", 2,
                            "Exclusive Left-turn + Through and Right-turn shared approach operation",
                            2, (("L",), ("T", "R"))),
        MovementCombination("EXCL_L__T__EXCL_R", 3, "Exclusive Left-turn + Through + Exclusive Right-turn",
                            3, (("L",), ("T",), ("R",))),
    ),
)

# ---------------------------------------------------------------------------
# R6-13  Delay model constants (Eq. 6.9-6.14, p. 6-13)
# ---------------------------------------------------------------------------
PROGRESSION_FACTOR = Coefficient(
    "R6-13a", "Multiplier on uniform delay d1 (equivalent progression adjustment factor)", "0.9", "-",
    ch6("Equation 6.9", 13, section="6.8.1"),
    notes=("'The calibration resulted in an equivalent progression adjustment factor of 0.9' (p. 6-14).",),
)
D1_CONSTANT = Coefficient("R6-13b", "Constant in uniform delay d1", "0.50", "-",
                          ch6("Equation 6.10", 13, section="6.8.1"))
D2_CONSTANT = Coefficient("R6-13c", "Constant in incremental delay d2", "900", "s/h",
                          ch6("Equation 6.11", 13, section="6.8.1"),
                          notes=("Inside the square root the constant 4 multiplies X: 4X/(cSI T) (R6-13e).",))
D3_CONSTANT = Coefficient("R6-13d", "Constant in initial queue delay d3", "1800", "s/h",
                          ch6("Equation 6.12", 13, section="6.8.1"))
D2_ROOT_CONSTANT = Coefficient("R6-13e", "Constant 4 in the square-root term of d2", "4", "-",
                               ch6("Equation 6.11", 13, section="6.8.1"))

# ---------------------------------------------------------------------------
# R6-14  Table 6.7 LOS by control delay (p. 6-15)
# ---------------------------------------------------------------------------
LOS_BY_DELAY = BandTable(
    id="R6-14",
    name="LOS based on Delay Criteria for Signalized Intersections",
    unit_of_bands="s/PCU (control delay)",
    source=ch6("Table 6.7", 15, section="6.9.1"),
    bands=(
        Band("A", "20", None, 20.0, None, None),
        Band("B", "20 and 40", 20.0, 40.0, None, None),
        Band("C", "40 and 65", 40.0, 65.0, None, None),
        Band("D", "65 and 95", 65.0, 95.0, None, None),
        Band("E", "95 and 130", 95.0, 130.0, None, None),
        Band("F", "> 130", 130.0, None, False, None),
    ),
    notes=("Printed without inequality signs for A to E. Boundary values: setting S6 (approved: worse LOS).",),
    errata=("E6-11",),
)

# ---------------------------------------------------------------------------
# R6-15  Table 6.8 LOS by v/c (guide) (p. 6-15)
# ---------------------------------------------------------------------------
LOS_BY_VC = BandTable(
    id="R6-15",
    name="LOS based on v/c Ratio Criteria for Signalized Intersections",
    unit_of_bands="- (volume-capacity ratio)",
    source=ch6("Table 6.8", 15, section="6.9.2"),
    bands=(
        Band("A", "< 0.45", None, 0.45, None, False),
        Band("B", "0.46 - 0.75", 0.46, 0.75, None, None),
        Band("C", "0.76 - 0.95", 0.76, 0.95, None, None),
        Band("D", "0.96 - 1.05*", 0.96, 1.05, None, None),
        Band("E", "1.06 - 1.10*", 1.06, 1.10, None, None),
        Band("F", "> 1.10*", 1.10, None, False, None),
    ),
    notes=(
        "*This needs to be interpreted as demand - capacity ratio",
        "Provided 'as a guide'; there is 'no definite existence of one-to-one correspondence' with Table 6.7 "
        "(p. 6-15). Gaps between printed bands (e.g. 0.45-0.46): setting S6 (approved: worse LOS).",
    ),
    errata=("E6-11",),
)

# ---------------------------------------------------------------------------
# R6-16  Field method constants (Annexure 6D, p. 6-31 to 6-32). Documentation only.
# ---------------------------------------------------------------------------
STOPPED_DELAY_CORRECTION = Coefficient(
    "R6-16a", "Empirical correction factor on stopped delay", "0.9", "-",
    ch6("Equation 6D.1", 31, section="Annexure 6D"), errata=("E6-15",))
STOPPED_TO_CONTROL_DELAY = Coefficient(
    "R6-16b", "Stopped delay to control delay conversion factor", "1.19", "-",
    ch6("Equation 6D.2", 32, section="Annexure 6D"))
COUNT_INTERVAL_PREFERRED = Coefficient(
    "R6-16c", "Preferred count interval", "5", "s", ch6("Annexure 6D", 31, section="Annexure 6D"),
    notes=("'preferably 5 seconds'",))
MIN_SURVEY_CYCLES = Coefficient(
    "R6-16d", "Minimum survey duration", "25", "consecutive cycles",
    ch6("Annexure 6D", 31, section="Annexure 6D"), notes=("'at least 25 consecutive cycles'",))

# ---------------------------------------------------------------------------
# Equations (R6-10 and the engine equations). Printed form and legend only.
# ---------------------------------------------------------------------------
_V = Variable
EQUATIONS = (
    EquationRecord("Eq 6.1", "Peak rate of flow", "v = V/PHF", r"v = \frac{V}{PHF}",
                   (_V("v", "peak rate of flow", "PCU/h"), _V("V", "peak hour volume", "PCU/h"),
                    _V("PHF", "peak hour factor", "-")),
                   (), ch6("Equation 6.1", 6, section="6.5.3.1"), errata=("E6-01",)),
    EquationRecord("Eq 6.2", "Unit base saturation flow", "USF0 = 630 (w < 7.0m); 1140 - 60w (7.0 <= w <= 10.5m); 500 (w > 10.5m)",
                   r"USF_0 = \begin{cases}630 & w<7.0\\1140-60w & 7.0\le w\le 10.5\\500 & w>10.5\end{cases}",
                   (_V("USF0", "Unit base saturation flow rate", "PCU/h/m"),
                    _V("w", "effective width of approach", "m")),
                   ("R6-05",), ch6("Equation 6.2", 9, section="6.6")),
    EquationRecord("Eq 6.3", "Prevailing saturation flow", "SF = w x USF0 x fbb x fbr x fis",
                   r"SF = w \times USF_0 \times f_{bb} \times f_{br} \times f_{is}",
                   (_V("SF", "Prevailing saturation flow rate", "PCU/h"),
                    _V("w", "effective width of the approach used by the movement group", "m"),
                    _V("fbb", "Adjustment factor for bus blockage due to curbside bus stop", "-"),
                    _V("fbr", "Adjustment factor for blockage of through vehicles by standing right turning vehicles", "-"),
                    _V("fis", "Adjustment factor for the initial surge of vehicles", "-")),
                   (), ch6("Equation 6.3", 9, section="6.6")),
    EquationRecord("Eq 6.4", "Bus blockage factor", "fbb = [w - 3(tb nB/3600)]/w",
                   r"f_{bb} = \frac{w - 3\left(\frac{t_b n_B}{3600}\right)}{w}",
                   (_V("w", "approach width", "m"), _V("tb", "average blockage time during green", "s"),
                    _V("nB", "number of buses stopping in an hour (max 200)", "buses/h")),
                   ("R6-06a", "R6-06b", "R6-06c", "R6-06d"), ch6("Equation 6.4", 10, section="6.6.1"),
                   conditions=("fbb <= 1", "nB <= 200"), errata=("E6-03",)),
    EquationRecord("Eq 6.5", "Right-turn blockage factor", "fbr = (w - wr)/w", r"f_{br} = \frac{w - w_r}{w}",
                   (_V("w", "approach width of the through movement", "m"),
                    _V("wr", "width along the median occupied by standing right-turn vehicles", "m")),
                   ("R6-08a", "R6-08b"), ch6("Equation 6.5", 10, section="6.6.2"),
                   conditions=("fbr <= 1", "w >= 7 (see E6-10)"), errata=("E6-03", "E6-10")),
    EquationRecord("Eq 6.6", "Capacity of movement group", "ci = SFi (gi/C)", r"c_i = SF_i\left(\frac{g_i}{C}\right)",
                   (_V("ci", "capacity of movement group i", "PCU/h"),
                    _V("SFi", "Prevailing saturation flow of the movement group", "PCU/h"),
                    _V("gi", "Effective green time for movement group i", "s"),
                    _V("C", "Overall cycle time (legend: Cy_Time)", "s")),
                   (), ch6("Equation 6.6", 12, section="6.7.1"), errata=("E6-13",)),
    EquationRecord("Eq 6.7", "Volume to capacity ratio", "Xi = (v/c)i = vi/(SFi(gi/CY_Time)) = vi*CY_Time/(SFi*gi)",
                   r"X_i = \left(\frac{v}{c}\right)_i = \frac{v_i \cdot CY}{SF_i \cdot g_i}",
                   (_V("Xi", "Degree of saturation of movement group i", "-"),
                    _V("vi", "Volume of movement group i", "PCU/h"),
                    _V("ci", "capacity of movement group i", "PCU/h")),
                   (), ch6("Equation 6.7", 12, section="6.7.2")),
    EquationRecord("Eq 6.8", "Critical v/c of intersection", "XI = Sum(v/SF)ci (CY_Time/(CY_Time - L))",
                   r"X_I = \sum\left(\frac{v}{SF}\right)_{ci}\left(\frac{CY}{CY - L}\right)",
                   (_V("XI", "critical volume to capacity ratio of intersection", "-"),
                    _V("(v/SF)ci", "flow ratio of critical movement group i", "-"),
                    _V("C", "cycle length", "s"), _V("L", "Total lost time per cycle", "s")),
                   (), ch6("Equation 6.8", 13, section="6.7.2"), errata=("E6-13",)),
    EquationRecord("Eq 6.9", "Control delay", "d = 0.9 * d1 + d2 + d3", r"d = 0.9\,d_1 + d_2 + d_3",
                   (_V("d", "control delay", "s/PCU"),),
                   ("R6-13a",), ch6("Equation 6.9", 13, section="6.8.1"), errata=("E6-03",)),
    EquationRecord("Eq 6.10", "Uniform delay",
                   "d1 = 0.50 C (1 - g/CY_Time)^2 / (1 - (g/CY_Time) min(X,1))",
                   r"d_1 = 0.50\,C\,\frac{(1 - g/CY)^2}{1 - (g/CY)\min(X,1)}",
                   (_V("g", "effective green period", "s"), _V("CY_Time", "Overall Cycle time", "s"),
                    _V("X", "Degree of saturation", "-")),
                   ("R6-13b",), ch6("Equation 6.10", 13, section="6.8.1")),
    EquationRecord("Eq 6.11", "Incremental delay",
                   "d2 = 900T[(X - 1) + sqrt((X - 1)^2 + 4X/(cSI T))]",
                   r"d_2 = 900T\left[(X-1) + \sqrt{(X-1)^2 + \frac{4X}{c_{SI}T}}\right]",
                   (_V("T", "Analysis period", "h"), _V("X", "Degree of saturation", "-"),
                    _V("cSI", "Capacity of the candidate signalized intersection (legend)", "PCU/h")),
                   ("R6-13c", "R6-13e"), ch6("Equation 6.11", 13, section="6.8.1"), errata=("E6-02",)),
    EquationRecord("Eq 6.12", "Initial queue delay",
                   "d3 = 0 if Qb = 0; 1800 Qb (1+u) t/(cSI T) if Qb != 0",
                   r"d_3 = \begin{cases}0 & Q_b=0\\ \frac{1800 Q_b(1+u)t}{c_{SI}T} & Q_b\ne 0\end{cases}",
                   (_V("Qb", "Initial Queue at the start of time period T", "PCU"),
                    _V("u", "demand parameter", "-"),
                    _V("t", "Duration of the demand met during the analysis period T", "h")),
                   ("R6-13d",), ch6("Equation 6.12", 13, section="6.8.1"), errata=("E6-02",)),
    EquationRecord("Eq 6.13", "Duration of unmet demand",
                   "t = 0 if Qb = 0; min(T, Qb/(cSI[1 - min(1,X)])) if Qb != 0",
                   r"t = \begin{cases}0 & Q_b=0\\ \min\left(T, \frac{Q_b}{c_{SI}[1-\min(1,X)]}\right) & Q_b\ne0\end{cases}",
                   (), (), ch6("Equation 6.13", 13, section="6.8.1")),
    EquationRecord("Eq 6.14", "Demand parameter",
                   "u = 0 if t < T; 1 - cT/(Qb[1 - min(1,X)]) otherwise",
                   r"u = \begin{cases}0 & t<T\\ 1-\frac{cT}{Q_b[1-\min(1,X)]} & \text{otherwise}\end{cases}",
                   (), (), ch6("Equation 6.14", 13, section="6.8.1")),
    EquationRecord("Eq 6.15", "Approach delay", "dA = Sum(di x Vi)/Sum(Vi)",
                   r"d_A = \frac{\sum d_i V_i}{\sum V_i}",
                   (_V("dA", "Average control delay of a specific approach A", "s/PCU"),
                    _V("di", "Average control delay for movement group i", "s/PCU"),
                    _V("Vi", "Volume of the movement group i", "PCU/h")),
                   (), ch6("Equation 6.15", 14, section="6.8.2")),
    EquationRecord("Eq 6.16", "Intersection delay", "dI = Sum(dA x VA)/Sum(VA)",
                   r"d_I = \frac{\sum d_A V_A}{\sum V_A}",
                   (_V("dA", "Average control delay of approach A (legend mislabelled, see E6-14)", "s/PCU"),
                    _V("VA", "Volume on approach A", "PCU/h")),
                   (), ch6("Equation 6.16", 14, section="6.8.2"), errata=("E6-14",)),
    # R6-10  Annexure 6G initial surge equations (optional alternative to Table 6.5)
    EquationRecord("Eq 6G.1", "Surge ratio", "SR = SFR/SFU", r"S_R = \frac{SF_R}{SF_U}",
                   (_V("SR", "surge ratio", "-"), _V("SFR", "Surge flow rate during initial time", "PCU/h"),
                    _V("SFU", "Uniform saturation flow rate achieved after the initial surge", "PCU/h")),
                   (), ch6("Equation 6G.1", 42, section="6G.4")),
    EquationRecord("Eq 6G.2", "Vehicles discharged with surge", "Ns = SFU x TU + SFR x TR",
                   r"N_s = SF_U T_U + SF_R T_R",
                   (_V("TU", "effective green time", "s"), _V("TR", "duration of surge/anticipation flow", "s")),
                   (), ch6("Equation 6G.2", 42, section="6G.4")),
    EquationRecord("Eq 6G.3", "Equivalence", "SFU x fIS x TU = SFU x TU + SFR x TR",
                   r"SF_U f_{IS} T_U = SF_U T_U + SF_R T_R", (), (), ch6("Equation 6G.3", 42, section="6G.4")),
    EquationRecord("Eq 6G.4", "Equivalence (rearranged)", "SFU x fIS = (SFU TU + SFR x TR)/TU = SFU(TU + SR x TR)/TU",
                   r"SF_U f_{IS} = \frac{SF_U(T_U + S_R T_R)}{T_U}", (), (),
                   ch6("Equation 6G.4", 43, section="6G.4")),
    EquationRecord("Eq 6G.5", "Initial surge factor, flare and anticipation", "fIS = (TU + SR x TR)/TU",
                   r"f_{IS} = \frac{T_U + S_R T_R}{T_U}", (), (),
                   ch6("Equation 6G.5", 43, section="6G.4"), errata=("E6-16",)),
    EquationRecord("Eq 6G.6", "Initial surge factor, flare only", "fIS = 1 + (TR/TU)(SR - 1)",
                   r"f_{IS} = 1 + \frac{T_R}{T_U}(S_R - 1)", (), (), ch6("Equation 6G.6", 43, section="6G.4")),
    # R6-16  Annexure 6D field method (documentation only in this release)
    EquationRecord("Eq 6D.1", "Average stopped delay", "ds = I x Sum(Vi)/Va x 0.9",
                   r"d_s = I \times \frac{\sum V_i}{V_a} \times 0.9",
                   (_V("ds", "Average stopped delay", "s/PCU"), _V("CI", "count interval", "s"),
                    _V("Vi", "Number of stopped vehicles at the end of count interval i", "PCU"),
                    _V("Va", "Total number of arriving vehicles during the survey period", "PCU")),
                   ("R6-16a",), ch6("Equation 6D.1", 31, section="Annexure 6D"), errata=("E6-15",)),
    EquationRecord("Eq 6D.2", "Control delay from stopped delay", "d = 1.19 x ds", r"d = 1.19\,d_s",
                   (_V("d", "Control delay", "s/PCU"), _V("ds", "Stopped delay", "s/PCU")),
                   ("R6-16b",), ch6("Equation 6D.2", 32, section="Annexure 6D")),
)

COEFFICIENTS = (
    PCU_HEAVY_SHARE_LIMIT, ANALYSIS_PERIOD, *USF0_CALIBRATION_RANGE,
    BUS_BLOCKAGE_TIME, BUS_BLOCKED_WIDTH, BUS_SECONDS_PER_HOUR, BUS_COUNT_CAP, BUS_STOP_ZONE,
    RT_BLOCKED_WIDTH, RT_MIN_APPROACH_WIDTH, RT_EXCLUSIVE_PHASE_WIDTH_HINT,
    SURGE_RATIO_LOW, SURGE_RATIO_HIGH,
    PROGRESSION_FACTOR, D1_CONSTANT, D2_CONSTANT, D3_CONSTANT, D2_ROOT_CONSTANT,
    STOPPED_DELAY_CORRECTION, STOPPED_TO_CONTROL_DELAY, COUNT_INTERVAL_PREFERRED, MIN_SURVEY_CYCLES,
)

TABLES = (VEHICLE_TYPES, PCU, MOVEMENT_COMBINATIONS)
BAND_TABLES = (INITIAL_SURGE, LOS_BY_DELAY, LOS_BY_VC, BUS_BLOCKAGE_BY_LAND_USE)
PIECEWISE = (USF0,)
RULES = FACTOR_RULES
