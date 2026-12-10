"""Chapter 9 (pedestrian facilities): form fields and presets for the shared services."""

from __future__ import annotations

from indo_hcm.engine.facilities.pedestrian import analyze
from indo_hcm.engine.facilities.pedestrian.inputs import FIELD_HELP, NONE, PedestrianInput, validate
from indo_hcm.engine.facilities.pedestrian.policy import Chapter9Policy
from indo_hcm.refdata import ch09_registry
from indo_hcm.refdata.ch09_pedestrian import ATTRIBUTES, LAND_USES, OBSTACLES, SHY
from indo_hcm.services import examples_ch09
from indo_hcm.services.facilities import FacilitySpec, FieldSpec, register

FLOW = {"facility_type": ("footpath", "stairway", "fob")}
FOOT = {"facility_type": ("footpath",)}
CROSS = {"facility_type": ("crosswalk",)}
SPEED = {"facility_type": ("stairway", "fob")}
DESIGN = {"facility_type": ("footpath",), "footpath_task": ("design",)}
QOS = {"facility_type": ("footpath",), "footpath_task": ("qos", "plos_qos")}
_EDGES = (NONE, *OBSTACLES)
_EDGE_LABELS = {NONE: "None", **dict(SHY.row_labels_as_printed)}
_LU = {k: k.title() for k in LAND_USES}

SPEC = register(FacilitySpec(
    key="pedestrian", chapter=9, title="Chapter 9: Pedestrian Facilities",
    input_cls=PedestrianInput, analyze=analyze, validate=validate, policy_cls=Chapter9Policy, registry=ch09_registry,
    fields=(
        FieldSpec("facility_type", "Facility", "select", default="footpath",
                  options=("footpath", "crosswalk", "stairway", "fob"),
                  labels={"footpath": "Footpath", "crosswalk": "Crosswalk (field delay)", "stairway": "Stairway",
                          "fob": "Foot over bridge"}, section="Facility"),
        FieldSpec("footpath_task", "Task", "select", default="plos", options=("plos", "plos_qos", "qos", "design"),
                  labels={"plos": "PLOS", "plos_qos": "PLOS and Walkability Index", "qos": "Walkability Index only",
                          "design": "Width for a target LOS"}, show_if=FOOT, section="Facility"),
        FieldSpec("land_use", "Land use", "select", default="COMMERCIAL", options=LAND_USES, labels=_LU,
                  show_if=FOOT, section="Facility"),
        FieldSpec("width", "Total width", "number", "m", None, optional=True, help=FIELD_HELP["width"], show_if=FLOW,
                  section="Width"),
        FieldSpec("edge_left", "Edge, side 1", "select", default=NONE, options=_EDGES, labels=_EDGE_LABELS,
                  help=FIELD_HELP["edge"], show_if=FLOW, section="Width"),
        FieldSpec("edge_right", "Edge, side 2", "select", default=NONE, options=_EDGES, labels=_EDGE_LABELS,
                  help=FIELD_HELP["edge"], show_if=FLOW, section="Width"),
        FieldSpec("extra_shy", "Other shy distances", "number", "m", 0.0, help=FIELD_HELP["extra_shy"], show_if=FLOW,
                  section="Width"),
        FieldSpec("peak_count", "Peak pedestrian count", "number", "ped", None, optional=True,
                  help=FIELD_HELP["peak_count"], show_if=FLOW, section="Flow"),
        FieldSpec("period_min", "Counting period", "number", "min", 15.0, optional=True,
                  help=FIELD_HELP["period_min"], show_if=FLOW, section="Flow"),
        FieldSpec("growth_rate", "Growth rate", "number", "%/year", 0.0, show_if=FLOW, section="Flow"),
        FieldSpec("years", "Years of growth", "int", "years", 0, show_if=FLOW, section="Flow"),
        FieldSpec("speed", "Observed walking speed (optional)", "number", "m/min", None, optional=True,
                  show_if=SPEED, section="Flow"),
        FieldSpec("target_los", "Target LOS", "select", default="C", options=("A", "B", "C", "D", "E"),
                  show_if=DESIGN, section="Design"),
        FieldSpec("design_rate", "Design flow (optional)", "number", "ped/min/m", None, optional=True,
                  help=FIELD_HELP["design_rate"], show_if=DESIGN, section="Design"),
        FieldSpec("delays", "Observed pedestrian delays", "text", "s", "", help=FIELD_HELP["delays"], show_if=CROSS,
                  section="Field data"),
        FieldSpec("avg_delay", "Average delay (if no list)", "number", "s", None, optional=True,
                  help=FIELD_HELP["avg_delay"], show_if=CROSS, section="Field data"),
        FieldSpec("weight_land_use", "Importance weights from", "select", default="",
                  options=("", *LAND_USES), labels={"": "Same as land use", **_LU},
                  help=FIELD_HELP["weight_land_use"], show_if=QOS, section="Walkability Index"),
        *(FieldSpec(f"rating_{i + 1}", f"B{i + 1} {a.replace('_', ' ')}", "int", "1-5", None, optional=True,
                    help=FIELD_HELP["rating"], show_if=QOS, section="Walkability Index")
          for i, a in enumerate(ATTRIBUTES)),
    ),
    presets=examples_ch09.PRESETS,
    preset_notes={"9.9.3": "The problem is residential but the manual uses the commercial weights (E9-06); "
                           "they are selected here so the printed 98.71 reproduces.",
                  "9.9.2": "The manual assumes 30 ped/min/m within LOS C (E9-08).",
                  "crosswalk": "Illustrative field data, not from the manual: crosswalk PLOS needs observed delays."},
    option_labels={"shy_degree": {"middle": "Middle value", "low": "Lower value", "high": "Higher value"},
                   "los_boundary": {"worse": "Worse LOS", "better": "Better LOS"},
                   "stair_fob_measure": {"flow": "Flow governs", "worse_of": "Worse of flow, speed, space"},
                   "growth": {"compound": "Compound growth"}},
    method_notes=("Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 9 only. Crosswalk PLOS uses field-observed "
                  "delay; the chapter has no delay model.",
                  "Interpretation settings S9-1 to S9-4 are printed on the steps they affect; manual errata E9-01 to "
                  "E9-10 are listed by id and never corrected silently."),
    step_help="Chapter 9 steps P1-P6 (flow facilities), C1-C2 (crosswalks), W1-W2 (Walkability Index).",
))
