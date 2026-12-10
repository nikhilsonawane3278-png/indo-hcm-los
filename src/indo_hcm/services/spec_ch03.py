"""Chapter 3 (multilane divided interurban highways): form fields and presets for the shared services."""

from __future__ import annotations

from indo_hcm.engine.facilities.multilane import analyze
from indo_hcm.engine.facilities.multilane.inputs import FIELD_HELP, MultilaneInput, validate
from indo_hcm.engine.facilities.multilane.policy import Chapter3Policy
from indo_hcm.refdata import ch03_registry
from indo_hcm.services import examples_ch03
from indo_hcm.services.facilities import FacilitySpec, FieldSpec, register

OPER, PLAN = {"analysis": ("operational",)}, {"analysis": ("planning",)}
CLASSIFIED = {"analysis": ("operational",), "flow_input": ("classified",)}

SPEC = register(FacilitySpec(
    key="multilane", chapter=3, title="Chapter 3: Multilane Divided Interurban Highways",
    input_cls=MultilaneInput, analyze=analyze, validate=validate, policy_cls=Chapter3Policy, registry=ch03_registry,
    classes=(("SC", "Standard car"), ("BC", "Big car / van"), ("TW", "Two-wheeler"), ("AUTO", "Auto rickshaw"),
             ("LCV", "LCV"), ("TAT", "Two/three axle truck"), ("MAT", "Multi-axle truck"), ("BUS", "Bus"),
             ("TT", "Tractor incl. trailer")),
    fields=(
        FieldSpec("highway_type", "Highway type", "select", default="FOUR_LANE_DIVIDED",
                  options=("FOUR_LANE_DIVIDED", "SIX_LANE_DIVIDED"),
                  labels={"FOUR_LANE_DIVIDED": "Four lane divided", "SIX_LANE_DIVIDED": "Six lane divided"},
                  section="Facility"),
        FieldSpec("terrain", "Terrain", "select", default="plain", options=("plain", "rolling"), section="Facility"),
        FieldSpec("analysis", "Analysis", "select", default="operational", options=("operational", "planning"),
                  labels={"operational": "Operational (existing traffic)", "planning": "Planning (AADT, K, D)"},
                  section="Facility"),
        FieldSpec("vos_base", "Operating speed of base section VOSbase", "number", "km/h", 100.0,
                  help=FIELD_HELP["vos_base"], section="Speed and geometry"),
        FieldSpec("iri", "Roughness IRI", "number", "m/km", 0.0, section="Speed and geometry"),
        FieldSpec("gradient", "Gradient GR", "number", "%", 0.0, section="Speed and geometry"),
        FieldSpec("curvature", "Curvature CU", "number", "deg/km", 0.0, section="Speed and geometry"),
        FieldSpec("paved_shoulder", "Paved shoulder width", "number", "m", 1.5, optional=True,
                  help=FIELD_HELP["paved_shoulder"], section="Speed and geometry"),
        FieldSpec("unpaved_shoulder", "Unpaved shoulder width UPSW", "number", "m", 0.0, optional=True,
                  section="Speed and geometry"),
        FieldSpec("median", "Median width", "number", "m", 2.5, optional=True, help=FIELD_HELP["median"],
                  section="Speed and geometry"),
        FieldSpec("flow_input", "Traffic given as", "select", default="classified", options=("classified", "pcu"),
                  labels={"classified": "Classified volume (veh/h)", "pcu": "Flow in PCU/h"}, show_if=OPER,
                  section="Traffic"),
        FieldSpec("volumes", "Directional volume", "classes", "veh/h", help=FIELD_HELP["volumes"],
                  show_if=CLASSIFIED, section="Traffic"),
        FieldSpec("flow_pcu", "Flow", "number", "PCU/h/direction", None, optional=True,
                  show_if={"analysis": ("operational",), "flow_input": ("pcu",)}, section="Traffic"),
        FieldSpec("sms", "Space mean speed of the stream", "number", "km/h", None, optional=True,
                  help=FIELD_HELP["sms"], show_if=OPER, section="Traffic"),
        FieldSpec("aadt", "AADT", "number", "veh/day", None, optional=True, show_if=PLAN, section="Traffic"),
        FieldSpec("k_factor", "K (peak hour share of AADT, fraction)", "number", "-", None, optional=True,
                  show_if=PLAN, section="Traffic"),
        FieldSpec("d_factor", "D (peak direction share, fraction)", "number", "-", None, optional=True,
                  show_if=PLAN, section="Traffic"),
        FieldSpec("composition", "Composition", "shares", "%", show_if=PLAN, section="Traffic"),
        FieldSpec("target_los", "Target LOS", "select", default="B", options=("A", "B", "C", "D", "E"),
                  show_if=PLAN, section="Traffic"),
    ),
    presets=examples_ch03.PRESETS,
    preset_notes={"3.12.1": "Method 1 (Se). For Method 2 choose S3-1 'pcu'; the example's own PCU factors differ "
                            "from Table 3.4 (E3-11).",
                  "3.12.3": "The example then repeats the check for a four-lane road: change the highway type.",
                  "3.12.4": "For the widened road set six lane, VOS 100 km/h and SMS 80 km/h."},
    option_labels={"flow_method": {"se": "Stream equivalency factor (Eq. 3.7/3.8)", "pcu": "PCU factors (Table 3.4)"},
                   "los_measure": {"density": "Density (recommended)", "vc": "v/c"},
                   "los_boundary": {"worse": "Worse LOS", "better": "Better LOS"}},
    method_notes=("Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 3 only. No value from any other manual or "
                  "chapter is used.",
                  "Interpretation settings S3-1 to S3-8 are printed on the steps they affect; manual errata E3-01 to "
                  "E3-15 are listed by id and never corrected silently."),
    step_help="Chapter 3 steps M1-M13.",
))
