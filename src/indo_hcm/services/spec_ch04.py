"""Chapter 4 (interurban and urban expressways): form fields and presets for the shared services."""

from __future__ import annotations

from indo_hcm.engine.facilities.expressway import analyze
from indo_hcm.engine.facilities.expressway.inputs import FIELD_HELP, ExpresswayInput, validate
from indo_hcm.engine.facilities.expressway.policy import Chapter4Policy
from indo_hcm.refdata import ch04_registry
from indo_hcm.services import examples_ch04
from indo_hcm.services.facilities import FacilitySpec, FieldSpec, register

OPER, DESIGN = {"analysis": ("operational",)}, {"analysis": ("design",)}

SPEC = register(FacilitySpec(
    key="expressway", chapter=4, title="Chapter 4: Interurban and Urban Expressways",
    input_cls=ExpresswayInput, analyze=analyze, validate=validate, policy_cls=Chapter4Policy, registry=ch04_registry,
    classes=(("SC", "Standard car"), ("BC", "Big car"), ("TW", "Two-wheeler (urban only)"),
             ("AUTO", "Auto rickshaw (urban only)"), ("LCV", "LCV"), ("BUS", "Bus"), ("TAT", "Two/three axle truck"),
             ("MAT", "Multi-axle truck")),
    fields=(
        FieldSpec("area", "Expressway", "select", default="INTERURBAN", options=("INTERURBAN", "URBAN"),
                  labels={"INTERURBAN": "Interurban", "URBAN": "Urban"}, section="Facility"),
        FieldSpec("analysis", "Analysis", "select", default="operational", options=("operational", "design"),
                  labels={"operational": "Operational (existing traffic)", "design": "Design (lanes required)"},
                  section="Facility"),
        FieldSpec("lanes", "Lanes per direction", "int", "lanes", 2, help=FIELD_HELP["lanes"], show_if=OPER,
                  section="Facility"),
        FieldSpec("grade", "Grade", "select", default="level", options=("level", "upgrade_3_5", "downgrade_3_5"),
                  labels={"level": "Level (up to 2 %)", "upgrade_3_5": "Upgrade +3.5 %",
                          "downgrade_3_5": "Downgrade -3.5 %"}, help=FIELD_HELP["grade"], section="Facility"),
        FieldSpec("flow_input", "Traffic given as", "select", default="classified", options=("classified", "pcu"),
                  labels={"classified": "Classified volume (veh/h)", "pcu": "Flow in PCU/h"}, section="Traffic"),
        FieldSpec("volumes", "Directional volume", "classes", "veh/h", help=FIELD_HELP["volumes"],
                  show_if={"analysis": ("operational",), "flow_input": ("classified",)}, section="Traffic"),
        FieldSpec("flow_pcu", "Flow", "number", "PCU/h/direction", None, optional=True,
                  show_if={"flow_input": ("pcu",)}, section="Traffic"),
        FieldSpec("sms", "Space mean speed of the stream", "number", "km/h", None, optional=True,
                  help=FIELD_HELP["sms"], show_if=OPER, section="Traffic"),
        FieldSpec("aadt", "AADT", "number", "PCU/day", None, optional=True,
                  show_if={"analysis": ("design",), "flow_input": ("classified",)}, section="Traffic"),
        FieldSpec("k_factor", "K (peak hour share of AADT, fraction)", "number", "-", None, optional=True,
                  show_if={"analysis": ("design",), "flow_input": ("classified",)}, section="Traffic"),
        FieldSpec("d_factor", "D (peak direction share, fraction)", "number", "-", None, optional=True,
                  show_if={"analysis": ("design",), "flow_input": ("classified",)}, section="Traffic"),
        FieldSpec("target_los", "Target LOS", "select", default="C", options=("A", "B", "C", "D", "E"),
                  show_if=DESIGN, section="Traffic"),
    ),
    presets=examples_ch04.PRESETS,
    preset_notes={"4.9.1": "Method 1 (Se). Method 2 in the example uses LCV PCU 3.15, outside Table 4.4 (E4-11).",
                  "4.9.3": "The problem repeats for K 0.08/0.10 and D 0.5/0.7: change K and D."},
    option_labels={"flow_method": {"se": "Stream equivalency factor (Eq. 4.8-4.11)", "pcu": "PCU values (Table 4.4)"},
                   "pcu_values": {"median": "Median", "vc_rule": "By v/c (Sec. 4.5.3.1)"},
                   "los_measure": {"density": "Density (recommended)", "vc": "v/c"},
                   "los_boundary": {"worse": "Worse LOS", "better": "Better LOS"}},
    method_notes=("Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 4 only. No value from any other manual or "
                  "chapter is used.",
                  "Interpretation settings S4-1 to S4-7 are printed on the steps they affect; manual errata E4-01 to "
                  "E4-14 are listed by id and never corrected silently."),
    step_help="Chapter 4 steps X1-X10.",
))
