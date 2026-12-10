"""Indo-HCM 2017, Chapter 8: Unsignalized Intersections. Reference data.

Every value below was re-checked against the page images of the manual
(PDF pages 314-334, printed pages 8-5 to 8-25) on 2026-12-10; see
docs/VERIFICATION_ch08.md.

Rules (approved Chapter 8 checklist, 2026-12-10):
* Values are as printed. Nothing is corrected here; known problems are
  registered in ``ch08_errata.py`` and cited by id on the affected entry.
* Chapter 8 data is kept apart from Chapter 6: this module imports nothing
  from the Chapter 6 modules, and no Chapter 6 value is reused.
* Calculation functions must read values from this module (through
  ``ch08_registry``), never type them in.
* Blank table cells (printed "-") stay blank. Nothing is filled from another
  column, row or manual.
"""

from __future__ import annotations

from indo_hcm.core.sources import ch8
from indo_hcm.refdata.schema import (
    Band,
    BandTable,
    Coefficient,
    EquationRecord,
    FlowTerm,
    GridTable,
    LinearFlowEquation,
    LookupTable,
    MovementEntry,
    PCUValue,
    Rule,
    Variable,
    VehicleClass,
)

CHAPTER = 8
TITLE = "Unsignalized Intersections"

# Keys used across the Chapter 8 tables (software names for printed labels).
FOUR_LANE = "FOUR_LANE_DIVIDED"
TWO_LANE = "TWO_LANE_UNDIVIDED"
CONFIGURATIONS = (FOUR_LANE, TWO_LANE)
RT_MAJOR = "RT_FROM_MAJOR"
RT_MINOR = "RT_FROM_MINOR"
TH_MINOR = "THROUGH_ON_MINOR"
ANALYSIS_ROWS = (RT_MAJOR, RT_MINOR, TH_MINOR)

# ---------------------------------------------------------------------------
# R8-01  Table 8.1 Vehicle types (p. 8-6)
# ---------------------------------------------------------------------------
VEHICLE_TYPES = LookupTable(
    id="R8-01",
    name="Vehicle Types",
    source=ch8("Table 8.1", 6, section="8.5.1"),
    entries=(
        VehicleClass("TW", 1, "Two Wheelers", "TW", "Motorized Two Wheelers including Bikes and Scooters", "motorized"),
        VehicleClass("AUTO", 2, "Motorized Auto rickshaws# (Three and Four Wheeled Rickshaws including electric rickshaws)",
                     "Auto", "All Motorized Auto Rickshaws", "motorized"),
        VehicleClass("SC", 3, "Small /Standard Cars", "SC", "Cars of engine capacity up to 1400 cc", "motorized"),
        VehicleClass("BC", 4, "Big Cars and Vans", "BC", "Cars of engine capacity more than 1400 cc", "motorized"),
        VehicleClass("LCV", 5, "Light Commercial Vehicles", "LCV",
                     "Commercial Pick Up Vans and Mini Trucks (up to Gross Vehicle Weight of 7.0 tonnes)", "motorized"),
        VehicleClass("TAT", 6, "Two / Three Axle Trucks", "TAT",
                     "Heavy Goods Vehicles (up to Gross Vehicle Weight of 25.2 tonnes)", "motorized"),
        VehicleClass("MAT", 7, "Multi Axle Trucks", "MAT",
                     "Multi Axle Goods Vehicles (more than Gross Vehicle Weight of 25.200 tonnes)", "motorized"),
        VehicleClass("BUS", 8, "Buses", "Bus", "Transport Vehicles", "motorized"),
        VehicleClass("TRAC", 9, "Tractors / Tractor with Trailers", "TRAC", "Medium Goods Vehicles", "motorized"),
        VehicleClass("CY", 10, "Cycles", "CY", "Slow Moving Vehicles (SMV)", "non-motorized"),
        VehicleClass("CY_RICK", 11, "Cycle Rickshaws", "CY RICK", "Slow Moving Vehicles (SMV)", "non-motorized"),
        VehicleClass("ADV", 12, "Animal Drawn Vehicles", "ADV", "Slow Moving Vehicles (SMV)", "non-motorized"),
    ),
    notes=("# Quantum of electric or e- rickshaws is insignificant in all the candidate intersections",),
    errata=("E8-20",),
)

# ---------------------------------------------------------------------------
# R8-02  Table 8.2 Priority ranks, with the movement numbering of Figure 8.8 (p. 8-7)
# ---------------------------------------------------------------------------
_M = MovementEntry
MOVEMENTS = LookupTable(
    id="R8-02",
    name="Priority Ranks for Different Movements (with Figure 8.8 movement numbering)",
    source=ch8("Table 8.2 and Figure 8.8", 7, section="8.5.1"),
    entries=(
        _M("M1", 1, "major", "A", "RT", "2", RT_MAJOR, True),
        _M("M2", 2, "major", "A", "T", "1", None, True),
        _M("M3", 3, "major", "A", "LT", "1", None, False),
        _M("M4", 4, "major", "B", "RT", "2", RT_MAJOR, False),
        _M("M5", 5, "major", "B", "T", "1", None, True),
        _M("M6", 6, "major", "B", "LT", "1", None, True),
        _M("M7", 7, "minor", "C", "RT", "3", RT_MINOR, True),
        _M("M8", 8, "minor", "C", "T", "4", TH_MINOR, False),
        _M("M9", 9, "minor", "C", "LT", "", None, True),
        _M("M10", 10, "minor", "D", "RT", "3", RT_MINOR, False),
        _M("M11", 11, "minor", "D", "T", "4", TH_MINOR, False),
        _M("M12", 12, "minor", "D", "LT", "", None, False),
    ),
    notes=(
        "Note: Movement 9 and 12 do not have significant effect on other traffic movements observed on Indian roads",
        "Figure 8.8 (a): three-legged intersection shows movements 1, 2, 5, 6, 7 and 9 only.",
        "Approach letters A-D are labels used by this software; the figure numbers movements only. "
        "A = approach of movements 1-3, B = 4-6 (major); C = 7-9, D = 10-12 (minor).",
        "analysis_row: the row of Tables 8.6-8.8 used for the movement (Sec. 8.5: right turn from major, "
        "right turn from minor, through movement on minor).",
    ),
)

# ---------------------------------------------------------------------------
# R8-03  Table 8.3 PCU values (p. 8-8)
# ---------------------------------------------------------------------------
PCU = LookupTable(
    id="R8-03",
    name="Suggested Passenger Car Units",
    source=ch8("Table 8.3", 8, section="8.5.2"),
    entries=(
        PCUValue("TW_MAJOR_THROUGH", "TW", "Motorized Two Wheelers", "0.48", "Through movement on major"),
        PCUValue("TW_OTHER", "TW", "Motorized Two Wheelers", "0.34", "All other movements"),
        PCUValue("AUTO", "AUTO", "Auto rickshaw", "0.98"),
        PCUValue("SC", "SC", "Small /Standard Cars", "1.00"),
        PCUValue("BC", "BC", "Big Cars and Vans", "1.29"),
        PCUValue("LCV", "LCV", "Light Commercial Vehicles", "1.70"),
        PCUValue("BUS", "BUS", "Buses", "2.29"),
        PCUValue("TAT", "TAT", "Two / Three Axle HCVs", "2.38"),
        PCUValue("MAT", "MAT", "Multi Axle HCVs", "3.06"),
        PCUValue("TRAC", "TRAC", "Tractors", "1.62"),
        PCUValue("TRAC_TRAILER", "TRAC", "Tractors with Trailer", "3.13"),
        PCUValue("CY", "CY", "Cycles", "0.42"),
        PCUValue("CY_RICK", "CY_RICK", "Cycle Rickshaws", "1.29"),
        PCUValue("ADV", "ADV", "Animal Drawn Vehicles", "3.85"),
    ),
    notes=(
        "Method used for obtaining PCU values is given in Annexure 8B (p. 8-7).",
        "Through movements on major are movements 2 and 5 (Figure 8.8).",
    ),
    errata=("E8-04", "E8-20"),
)

# ---------------------------------------------------------------------------
# R8-04  Table 8.4 Input data format (p. 8-8)
# ---------------------------------------------------------------------------
INPUT_FORMAT = Rule(
    id="R8-04",
    text_as_printed=(
        "Table 8.4: Typical Format for Input Data Recording. Date; Type: 3 approach / 4 approach; Location Details; "
        "Approach Details: Approach 1-4, Number of lanes, Divided/Undivided; Classified Traffic Volume Count "
        "(1-hour peak) for different movements: Movement 1 ... Movement 12 by Two Wheelers, Auto Rickshaws, "
        "Standard Cars, Big Cars, LCVs, 2 / 3 Axle Trucks, Others*. * Note: Number of columns in the above table "
        "may be increased / decreased depending upon vehicle types actually present at the study location"
    ),
    summary="Inputs are peak 1-hour classified counts per movement, plus approach lanes and divided/undivided.",
    source=ch8("Table 8.4", 8, section="8.5.2"),
)

# ---------------------------------------------------------------------------
# R8-05 .. R8-16  Equations 8.1-8.12 Conflicting flow (pp. 8-9 to 8-11)
# ---------------------------------------------------------------------------
_T = FlowTerm


def _flow(rid, eq, subject, config, printed, terms, page, notes=(), errata=()):
    return LinearFlowEquation(
        id=rid, name=f"Conflicting flow for movement {subject}", equation_id=f"Eq {eq}",
        subject_movement=subject, configuration=config, printed=printed,
        terms=tuple(_T(m, c) for m, c in terms),
        source=ch8(f"Equation {eq}", page, section="8.5.3"), notes=notes, errata=errata,
    )


CONFLICTING_FLOW = (
    _flow("R8-05", "8.1", 1, FOUR_LANE, "Vc,1 = v5", ((5, "1"),), 9, errata=("E8-26",)),
    _flow("R8-06", "8.2", 4, FOUR_LANE, "Vc,4 = v2", ((2, "1"),), 9, errata=("E8-26",)),
    _flow("R8-07", "8.3", 1, TWO_LANE, "Vc,1 = 1.5v5 + v6 + v7", ((5, "1.5"), (6, "1"), (7, "1")), 10),
    _flow("R8-08", "8.4", 4, TWO_LANE, "Vc,4 = 1.5v2 + v3 + v10", ((2, "1.5"), (3, "1"), (10, "1")), 10),
    _flow("R8-09", "8.5", 7, FOUR_LANE, "Vc,7 = v4 + v5 + v1 + 0.5v2", ((4, "1"), (5, "1"), (1, "1"), (2, "0.5")), 10),
    _flow("R8-10", "8.6", 10, FOUR_LANE, "Vc,10 = v1 + v2 + v4 + 0.5v5", ((1, "1"), (2, "1"), (4, "1"), (5, "0.5")), 10),
    _flow("R8-11", "8.7", 7, TWO_LANE, "Vc,7 = v4 + v5 + v1 + v2", ((4, "1"), (5, "1"), (1, "1"), (2, "1")), 10),
    _flow("R8-12", "8.8", 10, TWO_LANE, "Vc,10 = v1 + v2 + v4 + v5", ((1, "1"), (2, "1"), (4, "1"), (5, "1")), 10),
    _flow("R8-13", "8.9", 8, FOUR_LANE, "Vc,8 = v4 + v5 + v1 + v2 + v10",
          ((4, "1"), (5, "1"), (1, "1"), (2, "1"), (10, "1")), 11, errata=("E8-26",)),
    _flow("R8-14", "8.10", 11, FOUR_LANE, "Vc,11 = v1 + v2 + v4 + v5 + v7",
          ((1, "1"), (2, "1"), (4, "1"), (5, "1"), (7, "1")), 11, errata=("E8-26",)),
    _flow("R8-15", "8.11", 8, TWO_LANE, "Vc,8 = v4 + v5 + v1 + v2 + v3 + v10",
          ((4, "1"), (5, "1"), (1, "1"), (2, "1"), (3, "1"), (10, "1")), 11),
    _flow("R8-16", "8.12", 11, TWO_LANE, "Vc,11 = v1 + v2 + v4 + v5 + v6 + v7",
          ((1, "1"), (2, "1"), (4, "1"), (5, "1"), (6, "1"), (7, "1")), 11),
)

# ---------------------------------------------------------------------------
# R8-26  Table 8.5 Calculation of conflicting traffic flow (p. 8-11). Summary of Eq 8.1-8.12,
# stored separately as printed so that the two can be checked against each other.
# ---------------------------------------------------------------------------
CONFLICTING_FLOW_TABLE = GridTable(
    id="R8-26",
    name="Calculation of Conflicting Traffic Flow",
    unit="PCU/h (expression)",
    source=ch8("Table 8.5", 11, section="8.5.3"),
    rows=("1", "4", "7", "10", "8", "11"),
    columns=(TWO_LANE, FOUR_LANE),
    cells={
        ("1", TWO_LANE): "1.5v5 + v6 + v7", ("1", FOUR_LANE): "v5",
        ("4", TWO_LANE): "1.5v2 + v3 + v10", ("4", FOUR_LANE): "v2",
        ("7", TWO_LANE): "v4 + v5 + v1 + v2", ("7", FOUR_LANE): "v4 + v5 + v1 + 0.5v2",
        ("10", TWO_LANE): "v1 + v2 + v4 + v5", ("10", FOUR_LANE): "v1 + v2 + v4 + 0.5v5",
        ("8", TWO_LANE): "v4 + v5 + v1 + v2 + v3 + v10", ("8", FOUR_LANE): "v4 +v5 + v1 + v2 + v10",
        ("11", TWO_LANE): "v1 + v2 + v4 + v5 + v6 + v7", ("11", FOUR_LANE): "v1+ v2 + v4 + v5 + v7",
    },
    row_labels_as_printed={"1": "Rank 2: v1", "4": "Rank 2: v4", "7": "Rank 3: v7", "10": "Rank 3: v10",
                           "8": "Rank 4: v8", "11": "Rank 4: v11"},
    column_labels_as_printed={TWO_LANE: "Two lane major street", FOUR_LANE: "Four lane major street"},
    blank_marks=("--",),
    notes=("Header: Conflicting Flow (per hour). Rank 1 rows (v2, v3, v5, v6) are printed '--'.",),
)

# ---------------------------------------------------------------------------
# R8-27  Text rules on left turns and lanes in the conflicting flow (pp. 8-9 to 8-11)
# ---------------------------------------------------------------------------
FLOW_RULES = (
    Rule("R8-27a",
         "At intersections having four-lane divided major street configuration, the approaches are often flared or "
         "channelized and the effect of left turners (movement-6) from major road can be ignored (refer Figure 8.9). "
         "The conflicting traffic for right turn movements are presented in Equations 8.1 and 8.2. However, if left "
         "turn is not channelized or flared, left turn flow is to be added to the below equations while calculating "
         "the conflicting flow.",
         "Four-lane divided: Eq 8.1/8.2 as printed when the major left turn is channelized or flared; otherwise "
         "add the major left-turn flow.",
         ch8("Section 8.5.3, Rank 2 Movements", 9, section="8.5.3"), errata=("E8-26",)),
    Rule("R8-27b",
         "At the same time, when the major street is of two-lane undivided configuration, left turning movement is "
         "not channelized and in such cases, left turners from Major Street will conflict with the subject movement "
         "as well.",
         "Two-lane undivided: major left turns conflict (they appear in Eq 8.3/8.4).",
         ch8("Section 8.5.3, Rank 2 Movements", 9, section="8.5.3"), errata=("E8-26",)),
    Rule("R8-27c",
         "Since the major street left turns are channelized at intersections having four-lane divided major street, "
         "left turning movements can be ignored in the calculation of conflicting traffic ... For intersections having "
         "two-lane major street configuration or when left turn traffic emerging from major street is not channelized, "
         "major street left turners should be considered while calculating conflicting flow. This is done using "
         "Equations 8.11 and 8.12.",
         "Rank 4: Eq 8.9/8.10 for four-lane divided with channelized left turns; Eq 8.11/8.12 for two-lane, or when "
         "the major left turn is not channelized.",
         ch8("Section 8.5.3, Rank 4 Movements", 11, section="8.5.3"), errata=("E8-26",)),
    Rule("R8-27d",
         "In the case of multilane approaches, turning movement merges into the nearest lane and only faces conflict "
         "from traffic on this lane. Therefore, the contribution towards conflicting traffic is only the traffic flow "
         "on this particular lane.",
         "Lane-specific conflict on multilane approaches (no lane-split method is given).",
         ch8("Section 8.5.3", 9, section="8.5.3"), errata=("E8-23",)),
    Rule("R8-27e",
         "In case if the major street has multiple lanes, the subject movement competes only with the vehicles on the "
         "lane next to the median. ... For two-lane major streets, the entire flow on the merging street is to be "
         "included into calculation of conflicting flow rate.",
         "Rank 3: on a multilane major street only the median lane conflicts; on two-lane the entire flow.",
         ch8("Section 8.5.3, Rank 3 Movements", 10, section="8.5.3"), errata=("E8-23",)),
)

# ---------------------------------------------------------------------------
# R8-17  Table 8.6 Base critical gap (p. 8-12)
# ---------------------------------------------------------------------------
GAP_COLUMNS = ("TW", "AUTO", "SC", "BC", "LCV", "BUS", "TAT_MAT")
_GAP_COLUMN_LABELS = {"TW": "Two-Wheeler", "AUTO": "Auto rickshaw", "SC": "Standard Car", "BC": "Big Car",
                      "LCV": "LCV", "BUS": "Bus", "TAT_MAT": "TAT / MAT"}
_ROW_LABELS = {
    f"{FOUR_LANE}|{RT_MAJOR}": "Four lane divided intersection: Right turning from major to minor street",
    f"{FOUR_LANE}|{RT_MINOR}": "Four lane divided intersection: Right turning from minor to major street",
    f"{FOUR_LANE}|{TH_MINOR}": "Four lane divided intersection: Through traffic on minor",
    f"{TWO_LANE}|{RT_MAJOR}": "Two lane undivided intersection: Right turning from major to minor street",
    f"{TWO_LANE}|{RT_MINOR}": "Two lane undivided intersection: Right turning from minor to major street",
    f"{TWO_LANE}|{TH_MINOR}": "Two lane undivided intersection: Through traffic on minor",
}
_GRID_ROWS = tuple(_ROW_LABELS)


def _grid(rows_printed: dict[str, str]) -> dict[tuple[str, str], str]:
    cells = {}
    for row, line in rows_printed.items():
        values = line.split()
        if len(values) != len(GAP_COLUMNS):
            raise ValueError(f"row {row}: expected {len(GAP_COLUMNS)} cells")
        for col, v in zip(GAP_COLUMNS, values):
            cells[(row, col)] = v
    return cells


BASE_CRITICAL_GAP = GridTable(
    id="R8-17",
    name="Base Critical Gap Value",
    unit="s",
    source=ch8("Table 8.6", 12, section="8.5.4"),
    rows=_GRID_ROWS,
    columns=GAP_COLUMNS,
    cells=_grid({
        f"{FOUR_LANE}|{RT_MAJOR}": "2.5 2.7 2.7 2.9 3.3 3.6 3.8",
        f"{FOUR_LANE}|{RT_MINOR}": "3.5 3.7 3.8 4.1 4.9 5.5 5.7",
        f"{FOUR_LANE}|{TH_MINOR}": "5.8 5.9 6.8 7.6 7.9 7.9 8.6",
        f"{TWO_LANE}|{RT_MAJOR}": "2.9 3.2 3.5 3.9 - - -",
        f"{TWO_LANE}|{RT_MINOR}": "3.2 3.5 3.8 - - - -",
        f"{TWO_LANE}|{TH_MINOR}": "3.5 4.2 4.9 - - - -",
    }),
    row_labels_as_printed=_ROW_LABELS,
    column_labels_as_printed=_GAP_COLUMN_LABELS,
    notes=("In case, analyst would like to calculate critical gap based on site-specific data, method for "
           "extracting data presented in Annexure 8C can be used.",),
    errata=("E8-16", "E8-22", "E8-24"),
)

# ---------------------------------------------------------------------------
# R8-18  Large vehicles in Eq 8.13 (legend, p. 8-12)
# ---------------------------------------------------------------------------
LARGE_VEHICLE_DEFINITION = Rule(
    id="R8-18",
    text_as_printed=(
        "Where, is the critical gap (s) for vehicle type x, is the base critical gap value for corresponding vehicle "
        "type executing the same movement (as given in Table 8.6), is the adjustment factor for large vehicles "
        "(vehicle larger than big cars) and is the proportion of large vehicles in the conflicting traffic stream."
    ),
    summary="fLV applies to large vehicles, 'vehicle larger than big cars'; PLV is their share of the conflicting "
            "traffic stream. The class list and the unit of PLV are interpretation settings (S8-1, S8-2).",
    source=ch8("Equation 8.13 legend", 12, section="8.5.4"),
    errata=("E8-06", "E8-25"),
)

# ---------------------------------------------------------------------------
# R8-19  Table 8.7 Adjustment factor for large vehicles (p. 8-12)
# ---------------------------------------------------------------------------
LARGE_VEHICLE_FACTOR = GridTable(
    id="R8-19",
    name="Adjustment Factor for proportion of Large Vehicles in Conflicting Traffic Streams",
    unit="s",
    source=ch8("Table 8.7", 12, section="8.5.4"),
    rows=_GRID_ROWS,
    columns=GAP_COLUMNS,
    cells=_grid({
        f"{FOUR_LANE}|{RT_MAJOR}": "0.25 0.27 0.46 0.55 0.48 0.53 0.74",
        f"{FOUR_LANE}|{RT_MINOR}": "0.61 0.64 0.88 0.93 0.86 0.84 0.85",
        f"{FOUR_LANE}|{TH_MINOR}": "0.34 0.38 0.58 0.45 0.44 0.44 0.27",
        f"{TWO_LANE}|{RT_MAJOR}": "0.38 0.63 0.78 1.02 - - -",
        f"{TWO_LANE}|{RT_MINOR}": "0.07 0.07 0.01 - - - -",
        f"{TWO_LANE}|{TH_MINOR}": "0.07 0.07 0.07 - - - -",
    }),
    row_labels_as_printed={**_ROW_LABELS,
                           f"{TWO_LANE}|{TH_MINOR}": "Two-lane undivided intersection: Through Traffic on minor"},
    column_labels_as_printed=_GAP_COLUMN_LABELS,
    notes=("'-' indicates insufficient sample size for estimation of Critical Gap",
           "Unit: fLV multiplies ln(PLV) in Eq 8.13, so it is in seconds."),
    errata=("E8-05", "E8-16", "E8-22"),
)

# ---------------------------------------------------------------------------
# R8-20  Follow-up time (Sec. 8.5, p. 8-5)
# ---------------------------------------------------------------------------
FOLLOW_UP_SHARE = Coefficient(
    id="R8-20",
    name="Follow-up time as a share of the critical gap",
    printed="60",
    unit="% of critical gap",
    source=ch8("Section 8.5", 5, section="8.5"),
    notes=("'Using the critical gap for passenger cars (s), conflicting flow (PCUs/h) and assuming follow-up time as "
           "60 % of critical gap, the capacity (PCUs/h) for individual movements is estimated.'",
           "Both worked examples print the follow-up column as '0.6*col-2' (Tables 8.14, 8.19)."),
    errata=("E8-18",),
)

# ---------------------------------------------------------------------------
# R8-21  Eq 8.14 constant (p. 8-13)
# ---------------------------------------------------------------------------
SECONDS_PER_HOUR = Coefficient(
    id="R8-21",
    name="Divisor 3600 in Eq 8.14 (flows in PCU/h, gaps in s)",
    printed="3600",
    unit="s/h",
    source=ch8("Equation 8.14", 13, section="8.5.5"),
)

# ---------------------------------------------------------------------------
# R8-22  Table 8.8 Adjustment factors a and b (p. 8-13)
# ---------------------------------------------------------------------------
CAPACITY_FACTORS = GridTable(
    id="R8-22",
    name="Adjustment Factors for Capacity Model",
    unit="a: -, b: s",
    source=ch8("Table 8.8", 13, section="8.5.5"),
    rows=(f"{FOUR_LANE}|a", f"{FOUR_LANE}|b", f"{TWO_LANE}|a", f"{TWO_LANE}|b"),
    columns=ANALYSIS_ROWS,
    cells={
        (f"{FOUR_LANE}|a", RT_MAJOR): "0.80", (f"{FOUR_LANE}|a", RT_MINOR): "1.00", (f"{FOUR_LANE}|a", TH_MINOR): "0.90",
        (f"{FOUR_LANE}|b", RT_MAJOR): "1.30", (f"{FOUR_LANE}|b", RT_MINOR): "2.16", (f"{FOUR_LANE}|b", TH_MINOR): "5.04",
        (f"{TWO_LANE}|a", RT_MAJOR): "0.70", (f"{TWO_LANE}|a", RT_MINOR): "0.80", (f"{TWO_LANE}|a", TH_MINOR): "1.10",
        (f"{TWO_LANE}|b", RT_MAJOR): "-0.11", (f"{TWO_LANE}|b", RT_MINOR): "0.72", (f"{TWO_LANE}|b", TH_MINOR): "0.72",
    },
    row_labels_as_printed={f"{FOUR_LANE}|a": "Four-lane divided, a", f"{FOUR_LANE}|b": "Four-lane divided, b",
                           f"{TWO_LANE}|a": "Two-lane undivided, a", f"{TWO_LANE}|b": "Two-lane undivided, b"},
    column_labels_as_printed={RT_MAJOR: "Right Turn from Major", RT_MINOR: "Right Turn from Minor",
                              TH_MINOR: "Through on Minor"},
    notes=("'The value of adjustment factor \"b\" for right turn from major at intersections having 2 lane Major "
           "Street is negative, while the values of all other factors are positive. As such, the negative value of "
           "adjustment factor to account for the aggressive behaviour of minor street right turners in the above "
           "typology of intersection.' (p. 8-13)",),
)

# ---------------------------------------------------------------------------
# R8-23  Table 8.9 LOS by v/c (p. 8-13)
# ---------------------------------------------------------------------------
LOS_BY_VC = BandTable(
    id="R8-23",
    name="Level of Service at Unsignalized Intersection",
    unit_of_bands="- (volume-capacity ratio, per movement)",
    source=ch8("Table 8.9", 13, section="8.5.6"),
    bands=(
        Band("A", "< 0.15", None, 0.15, None, False),
        Band("B", "0.16 - 0.35", 0.16, 0.35, None, None),
        Band("C", "0.36 - 0.55", 0.36, 0.55, None, None),
        Band("D", "0.56 - 0.80", 0.56, 0.80, None, None),
        Band("E", "0.81 - 1.00", 0.81, 1.00, None, None),
        Band("F", "> 1.00", 1.00, None, False, None),
    ),
    notes=("'LOS in the manual is defined based on the ratio between volume and capacity for each individual "
           "movement' (p. 8-13). No intersection-level LOS is given.",
           "Gaps between printed bands (0.15-0.16, 0.35-0.36, 0.55-0.56, 0.80-0.81): setting S8-12 "
           "(approved: worse LOS)."),
    errata=("E8-17",),
)

# ---------------------------------------------------------------------------
# R8-24, R8-25  Annexures 8A and 8B (pp. 8-22 to 8-24). Site-specific methods.
# ---------------------------------------------------------------------------
ANNEX_8A = Rule(
    id="R8-24",
    text_as_printed=(
        "The minimum value of time for which this inequality is satisfied is given by the point of intersection of "
        "the two cumulative curves as shown in Figure 8A.2 ... the critical gap for the subject movement under the "
        "given conditions at the intersection is 3.4 seconds"
    ),
    summary="Occupancy Time Method: the site-specific critical gap is where the cumulative curves of occupancy time "
            "(Fot) and 1 - accepted gap (1 - Fa) intersect. Used only as an optional, labelled site-specific "
            "override of tc (approved); the 3.4 s is the annexure's illustration, not a design value.",
    source=ch8("Annexure 8A, Equation 8A.1 and Figure 8A.2", 23, section="Annexure 8A"),
)

ANNEX_8B = Rule(
    id="R8-25",
    text_as_printed=(
        "Thus, the PCU factors at an unsignalized intersection can be estimated by considering the relative "
        "occupancy times and their widths, as presented in Equation 8C.1."
    ),
    summary="Site-specific PCU from occupancy time and width (equation printed as 8C.1 in Annexure 8B). Used only "
            "as an optional, labelled site-specific override of Table 8.3 (approved).",
    source=ch8("Annexure 8B", 24, section="Annexure 8B"),
    errata=("E8-15",),
)

# ---------------------------------------------------------------------------
# R8-28  Base intersection conditions (Sec. 8.3, p. 8-4)
# ---------------------------------------------------------------------------
_S83 = ch8("Section 8.3", 4, section="8.3")
BASE_CONDITIONS = (
    Rule("R8-28a", "Number of intersecting approaches = 3 or 4", "Three or four approaches.", _S83),
    Rule("R8-28b", "Angle of intersection at 90 degrees on a three or four-legged intersection with a deviation of "
                   "+/- 10 degrees.", "Intersection angle 90 +/- 10 degrees.", _S83),
    Rule("R8-28c", "2 or 4 lane divided major road", "Major road two or four lanes, divided.", _S83,
         errata=("E8-16",)),
    Rule("R8-28d", "Negligible presence of non-motorized traffic, on-street parking, hawkers or any other landuse "
                   "activities within 75 m from the centre of the intersection",
         "No significant NMT, parking, hawkers or land-use activity within 75 m.", _S83),
    Rule("R8-28e", "No gradient on the intersecting approaches", "No gradient.", _S83),
    Rule("R8-28f", "Safe stopping sight distance is available", "Safe stopping sight distance available.", _S83),
    Rule("R8-28g", "No speed breakers on any approach within 75 m from the centre of intersection",
         "No speed breakers within 75 m.", _S83),
    Rule("R8-28h", "If the candidate intersection considered by the analyst does not conform to the previously "
                   "mentioned conditions, then such intersections are to be classified as non-base intersections and "
                   "adjustment factors need to be applied for deviations from the base conditions.",
         "Non-base intersections need adjustment factors; none are given (S8-7: warning).", _S83,
         errata=("E8-21",)),
)

# ---------------------------------------------------------------------------
# R8-29  Scope statements
# ---------------------------------------------------------------------------
SCOPE_RULES = (
    Rule("R8-29a",
         "The methodology presented in this section estimates the capacity of three movements i.e. right turn from "
         "major street, right turn from minor street and through movement on minor street occurring on three legged "
         "as well as four legged unsignalized intersections.",
         "Only right turn from major, right turn from minor and through on minor are analysed.",
         ch8("Section 8.5", 5, section="8.5")),
    Rule("R8-29b",
         "This chapter presents the concepts and procedures for the estimation of capacity and Level of Service (LOS) "
         "offered by the three legged and four legged unsignalized intersections only.",
         "Three- and four-legged intersections only.", ch8("Section 8.4", 4, section="8.4")),
    Rule("R8-29c",
         "Due to the absence of strict priority rules ... no distinction is made in this manual between a TWSC and "
         "AWSC intersection.",
         "No TWSC/AWSC distinction.", ch8("Section 8.1", 1, section="8.1")),
    Rule("R8-29d",
         "Therefore, LOS in the manual is defined based on the ratio between volume and capacity for each individual "
         "movement.",
         "LOS per analysed movement from v/c; no delay-based or intersection-level LOS.",
         ch8("Section 8.5.6", 13, section="8.5.6")),
)

# ---------------------------------------------------------------------------
# Equation records (display and citation)
# ---------------------------------------------------------------------------
_V = Variable
_v = lambda n: _V(f"v{n}", f"flow of movement {n}", "PCU/h")  # noqa: E731


def _flow_record(f: LinearFlowEquation) -> EquationRecord:
    latex = f.printed.replace("Vc,", "V_{c,").replace(" = ", "} = ")
    for n in range(12, 0, -1):
        latex = latex.replace(f"v{n}", f"v_{{{n}}}")
    conditions = (f"{'Four-lane divided' if f.configuration == FOUR_LANE else 'Two-lane undivided'} major street",)
    return EquationRecord(
        f.equation_id, f.name, f.printed, latex,
        (_V(f"Vc,{f.subject_movement}", f"conflicting flow rate for movement {f.subject_movement}", "PCU/h"),
         *(_v(t.movement) for t in f.terms)),
        (f.id,), f.source, conditions=conditions, errata=f.errata,
    )


EQUATIONS = (
    *(_flow_record(f) for f in CONFLICTING_FLOW),
    EquationRecord("Eq 8.13", "Critical gap adjusted for large vehicles",
                   "tc,x = tc,base + fLV x ln (PLV)",
                   r"t_{c,x} = t_{c,base} + f_{LV} \times \ln(P_{LV})",
                   (_V("tc,x", "critical gap (s) for vehicle type x (legend; symbols missing in print)", "s"),
                    _V("tc,base", "base critical gap value for corresponding vehicle type executing the same "
                                  "movement (as given in Table 8.6)", "s"),
                    _V("fLV", "adjustment factor for large vehicles (vehicle larger than big cars)", "s"),
                    _V("PLV", "proportion of large vehicles in the conflicting traffic stream", "see S8-1")),
                   ("R8-17", "R8-19", "R8-18"), ch8("Equation 8.13", 12, section="8.5.4"),
                   errata=("E8-05", "E8-06", "E8-25")),
    EquationRecord("Eq 8.14", "Capacity of a movement (gap acceptance)",
                   "Cx = a x Vc,x x e^(-Vc,x (tc,x - b)/3600) / (1 - e^(-Vc,x tf,x/3600))",
                   r"C_x = a \times V_{c,x}\,\frac{e^{-V_{c,x}(t_{c,x}-b)/3600}}{1-e^{-V_{c,x}t_{f,x}/3600}}",
                   (_V("Cx", "capacity of movement 'x'", "PCU/h"),
                    _V("Vc,x", "conflicting flow rate corresponding to movement x", "PCU/h"),
                    _V("tc,x", "critical gap of standard passenger cars for movement 'x'", "s"),
                    _V("tf,x", "follow-up time for movement 'x'", "s"),
                    _V("a, b", "adjustment factors based on intersection geometry (Table 8.8)", "-, s")),
                   ("R8-21", "R8-22", "R8-20"), ch8("Equation 8.14", 13, section="8.5.5"),
                   errata=("E8-14", "E8-25")),
    EquationRecord("Eq 8A.1", "Occupancy Time Method condition",
                   "P(ta > t) > P(OT < t)",
                   r"P(t_a > t) > P(OT < t)",
                   (_V("ta", "accepted gap or lag", "s"),
                    _V("t", "gap or lag being offered to minor street driver", "s"),
                    _V("OT", "occupancy time of the subject vehicle", "s")),
                   ("R8-24",), ch8("Equation 8A.1", 23, section="Annexure 8A")),
    EquationRecord("Eq 8C.1", "PCU from occupancy time and width (Annexure 8B)",
                   "PCUi = (OTi / OTcs) x (Wi / Wcs)",
                   r"PCU_i = \frac{OT_i}{OT_{cs}} \times \frac{W_i}{W_{cs}}",
                   (_V("OTi", "Average occupancy time of a vehicle type i", "s"),
                    _V("OTsc", "Average occupancy of standard car", "s"),
                    _V("wsc", "Width of standard car", "m"),
                    _V("wi", "Width of vehicle type 'i'", "m"),
                    _V("PCUi", "PCU for vehicle type 'i'", "PCU")),
                   ("R8-25",), ch8("Equation 8C.1", 24, section="Annexure 8B"), errata=("E8-15",)),
)

COEFFICIENTS = (FOLLOW_UP_SHARE, SECONDS_PER_HOUR)
TABLES = (VEHICLE_TYPES, MOVEMENTS, PCU)
GRID_TABLES = (CONFLICTING_FLOW_TABLE, BASE_CRITICAL_GAP, LARGE_VEHICLE_FACTOR, CAPACITY_FACTORS)
BAND_TABLES = (LOS_BY_VC,)
RULES = (INPUT_FORMAT, LARGE_VEHICLE_DEFINITION, ANNEX_8A, ANNEX_8B, *FLOW_RULES, *BASE_CONDITIONS, *SCOPE_RULES)
FLOW_EQUATIONS = CONFLICTING_FLOW
