"""Chapter 2 (single, intermediate and two lane interurban roads): form fields and presets for the shared services."""

from __future__ import annotations

from indo_hcm.engine.facilities.two_lane import analyze
from indo_hcm.engine.facilities.two_lane.inputs import CAPACITY_BASIS, FIELD_HELP, TwoLaneInput, validate
from indo_hcm.engine.facilities.two_lane.policy import Chapter2Policy
from indo_hcm.refdata import ch02_registry
from indo_hcm.refdata.ch02_two_lane import ROAD_TYPES
from indo_hcm.services import examples_ch02
from indo_hcm.services.facilities import FacilitySpec, FieldSpec, register

SPEC = register(FacilitySpec(
    key="two_lane", chapter=2, title="Chapter 2: Single, Intermediate and Two Lane Interurban Roads",
    input_cls=TwoLaneInput, analyze=analyze, validate=validate, policy_cls=Chapter2Policy, registry=ch02_registry,
    classes=(("SC", "Standard car"), ("BC", "Big car / van"), ("TW", "Two-wheeler"), ("AUTO", "Auto rickshaw"),
             ("BUS", "Bus"), ("LCV", "LCV"), ("TAT", "Two/three axle truck"), ("MAT", "Multi-axle truck"),
             ("TT", "Tractor / tractor-trailer"), ("CY", "Bicycle"), ("CYR", "Cycle rickshaw"),
             ("ADV", "Animal drawn vehicle")),
    fields=(
        FieldSpec("road_type", "Road type", "select", default="TWO_LANE", options=ROAD_TYPES,
                  labels={"TWO_LANE": "Two lane (7.0 m)", "INTERMEDIATE_LANE": "Intermediate lane (5.5-6.0 m)",
                          "SINGLE_LANE": "Single lane (3.75 m)"}, section="Facility"),
        FieldSpec("capacity_basis", "Capacity from", "select", default="operating_speed", options=CAPACITY_BASIS,
                  labels={"operating_speed": "Operating speed (Eq 2.10-2.12)", "roughness": "Roughness (Eq 2.17-2.20)",
                          "operating_speed_from_iri": "Operating speed from roughness (Eq 2.15/2.16)",
                          "hill": "Hill road geometry (Eq 2.13/2.14)", "given": "Measured base capacity"},
                  section="Capacity"),
        FieldSpec("operating_speed", "Operating speed VOS", "number", "km/h", None, optional=True,
                  help=FIELD_HELP["operating_speed"], show_if={"capacity_basis": ("operating_speed",)},
                  section="Capacity"),
        FieldSpec("iri", "Roughness IRI", "number", "m/km", None, optional=True,
                  show_if={"capacity_basis": ("roughness", "operating_speed_from_iri")}, section="Capacity"),
        FieldSpec("gradient", "Gradient", "number", "%", None, optional=True, show_if={"capacity_basis": ("hill",)},
                  section="Capacity"),
        FieldSpec("curvature", "Curvature", "number", "deg/km", None, optional=True,
                  show_if={"capacity_basis": ("hill",)}, section="Capacity"),
        FieldSpec("base_capacity", "Base capacity", "number", "PCU/h (two-way)", None, optional=True,
                  help=FIELD_HELP["base_capacity"], show_if={"capacity_basis": ("given",)}, section="Capacity"),
        FieldSpec("width", "Carriageway width", "number", "m", None, optional=True, help=FIELD_HELP["width"],
                  section="Adjustments"),
        FieldSpec("paved_shoulder", "Paved shoulder width (two lane)", "number", "m", 0.0, section="Adjustments"),
        FieldSpec("split", "Directional split (heavier direction)", "number", "%", None, optional=True, help=FIELD_HELP["split"],
                  section="Adjustments"),
        FieldSpec("flow_input", "Traffic given as", "select", default="classified", options=("classified", "pcu"),
                  labels={"classified": "Classified volume (veh/h, two-way)", "pcu": "Flow in PCU/h (two-way)"},
                  section="Traffic"),
        FieldSpec("volumes", "Two-way volume", "classes", "veh/h", help=FIELD_HELP["volumes"],
                  show_if={"flow_input": ("classified",)}, section="Traffic"),
        FieldSpec("flow_pcu", "Two-way flow", "number", "PCU/h", None, optional=True, show_if={"flow_input": ("pcu",)},
                  section="Traffic"),
        FieldSpec("aadt_pcu", "AADT (optional)", "number", "PCU/day", None, optional=True, help=FIELD_HELP["aadt_pcu"],
                  section="Traffic"),
    ),
    presets=examples_ch02.PRESETS,
    preset_notes={"2.12.2": "Base capacity 2946 PCU/h as printed (the example gives no operating speed, E2-09). For "
                            "Method 2 choose S2-1 'se' (903 PCU/h).",
                  "2.12.3": "Change gradient/curvature for sections II-V (Table 2.14)."},
    option_labels={"flow_method": {"pcu_interpolated": "PCU by composition (Eq 2.24)", "pcu_median": "Table 2.4 median",
                                   "se": "Stream equivalency factor (Eq 2.6/2.7)"},
                   "nfpc_capacity": {"adjusted": "Adjusted capacity", "base": "Base capacity"},
                   "factor_interpolation": {"linear": "Linear", "lower_point": "Lower tabulated point"},
                   "los_boundary": {"worse": "Worse LOS", "better": "Better LOS"}},
    method_notes=("Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 2 only (the follower equation is the "
                  "chapter's own, printed as Executive Summary Eq 5). No value from any other manual is used.",
                  "Interpretation settings S2-1 to S2-6 are printed on the steps they affect; manual errata E2-01 to "
                  "E2-14 are listed by id and never corrected silently."),
    step_help="Chapter 2 steps T1-T10.",
))
