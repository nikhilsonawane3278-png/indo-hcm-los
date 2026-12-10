"""Chapter 5 (urban roads): form fields and presets for the shared services."""

from __future__ import annotations

from indo_hcm.engine.facilities.urban import analyze
from indo_hcm.engine.facilities.urban.inputs import FIELD_HELP, UrbanRoadInput, validate
from indo_hcm.engine.facilities.urban.policy import Chapter5Policy
from indo_hcm.refdata import ch05_registry
from indo_hcm.refdata.ch05_urban_roads import ROAD_TYPES
from indo_hcm.services import examples_ch05
from indo_hcm.services.facilities import FacilitySpec, FieldSpec, register

OPER = {"analysis": ("operational",)}

SPEC = register(FacilitySpec(
    key="urban", chapter=5, title="Chapter 5: Urban Roads",
    input_cls=UrbanRoadInput, analyze=analyze, validate=validate, policy_cls=Chapter5Policy, registry=ch05_registry,
    classes=(("TW", "Two-wheeler"), ("AUTO", "Auto rickshaw"), ("CAR", "Car (small and big)"), ("BUS", "Bus"),
             ("MB", "Mini bus"), ("LCV", "LCV"), ("TAT", "Two/three axle truck"), ("MAT", "Multi-axle truck"),
             ("TT", "Tractor-trailer"), ("CYCLE", "Bicycle"), ("CYR", "Cycle rickshaw")),
    fields=(
        FieldSpec("analysis", "Analysis", "select", default="operational", options=("operational", "design"),
                  labels={"operational": "Operational (existing road)", "design": "Design (road width for LOS C)"},
                  section="Facility"),
        FieldSpec("road_type", "Road type", "select", default="FOUR_LANE_DIVIDED", options=ROAD_TYPES,
                  labels={t: t.replace("_", " ").capitalize() for t in ROAD_TYPES}, show_if=OPER, section="Facility"),
        FieldSpec("capacity_basis", "Capacity from", "select", default="table", options=("table", "operating_speed"),
                  labels={"table": "Table 5.4", "operating_speed": "Operating speed (Eq 5.4, divided roads)"},
                  show_if=OPER, section="Facility"),
        FieldSpec("operating_speed", "Operating speed (85th percentile car free speed)", "number", "km/h", None,
                  optional=True, help=FIELD_HELP["operating_speed"], show_if={"capacity_basis": ("operating_speed",)},
                  section="Facility"),
        FieldSpec("flow_input", "Traffic given as", "select", default="classified", options=("classified", "pcu"),
                  labels={"classified": "Classified volume (veh/h)", "pcu": "Flow in PCU/h"}, section="Traffic"),
        FieldSpec("volumes", "Volume", "classes", "veh/h", help=FIELD_HELP["volumes"],
                  show_if={"flow_input": ("classified",)}, section="Traffic"),
        FieldSpec("flow_pcu", "Flow", "number", "PCU/h", None, optional=True, show_if={"flow_input": ("pcu",)},
                  section="Traffic"),
        FieldSpec("stream_speed", "Stream speed (optional)", "number", "km/h", None, optional=True,
                  help=FIELD_HELP["stream_speed"], show_if=OPER, section="Traffic"),
        FieldSpec("ffs", "Free-flow speed (optional)", "number", "km/h", None, optional=True, show_if=OPER,
                  section="Traffic"),
        FieldSpec("growth_rate", "Growth rate", "number", "%/year", 0.0, help=FIELD_HELP["growth_rate"],
                  show_if={"analysis": ("design",)}, section="Traffic"),
        FieldSpec("years", "Design period", "int", "years", 0, show_if={"analysis": ("design",)}, section="Traffic"),
        FieldSpec("parking", "On-street parking", "select", default="none",
                  options=("none", "long_term", "short_term"),
                  labels={"none": "None", "long_term": "Long term (Table 5.9)", "short_term": "Short term (Table 5.10)"},
                  show_if=OPER, section="Side friction"),
        FieldSpec("parking_value", "Parking intensity", "number", "% length or manoeuvres/km/h", None, optional=True,
                  help=FIELD_HELP["parking_value"], show_if={"parking": ("long_term", "short_term")},
                  section="Side friction"),
        FieldSpec("bus_stop", "Bus stop", "select", default="none", options=("none", "kerbside", "bus_bay"),
                  labels={"none": "None", "kerbside": "Kerbside", "bus_bay": "Bus bay"}, show_if=OPER,
                  section="Side friction"),
        FieldSpec("buses_per_hour", "Bus arrivals", "number", "buses/h", None, optional=True,
                  show_if={"bus_stop": ("kerbside", "bus_bay")}, section="Side friction"),
        FieldSpec("access_movements", "Access point entries + exits", "number", "veh/h", None, optional=True,
                  help=FIELD_HELP["access_movements"], show_if=OPER, section="Side friction"),
    ),
    presets=examples_ch05.PRESETS,
    preset_notes={"5.5.1A": "The example's LOS uses Method 2 (Se): choose S5-1 'se' to reproduce 3027 PCU/h.",
                  "5.5.1B": "Choose S5-1 'se' to follow the example's flow.",
                  "5.5.2": "The printed LOS D comes from an arithmetic error (12 x 5.90 printed 710, E5-10)."},
    option_labels={"flow_method": {"pcu": "Median PCU values (Method 1)", "se": "Stream equivalency factor (Eq 5.2/5.3)"},
                   "pcu_table": {"by_analysis": "Table 5.3 existing / Table 5.2 planning", "table_5_2": "Table 5.2"},
                   "missing_pcu": {"table_5_2": "Table 5.2 median, with warning", "error": "Stop"},
                   "los_measure": {"vc": "v/c", "ffs": "% of free-flow speed", "worse_of": "Worse of the two"},
                   "los_boundary": {"worse": "Worse LOS", "better": "Better LOS"}},
    method_notes=("Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 5 only. No value from any other manual or "
                  "chapter is used.",
                  "Interpretation settings S5-1 to S5-5 are printed on the steps they affect; manual errata E5-01 to "
                  "E5-13 are listed by id and never corrected silently."),
    step_help="Chapter 5 steps U1-U12.",
))
