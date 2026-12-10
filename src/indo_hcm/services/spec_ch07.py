"""Chapter 7 (roundabouts): form fields and presets for the shared services."""

from __future__ import annotations

from indo_hcm.engine.facilities.roundabout import analyze
from indo_hcm.engine.facilities.roundabout.inputs import FIELD_HELP, RoundaboutInput, validate
from indo_hcm.engine.facilities.roundabout.policy import Chapter7Policy
from indo_hcm.refdata import ch07_registry
from indo_hcm.services import examples_ch07
from indo_hcm.services.facilities import FacilitySpec, FieldSpec, register

CL, PC = {"flow_input": ("classified",)}, {"flow_input": ("pcu",)}
_ARMS = (1, 2, 3, 4)

SPEC = register(FacilitySpec(
    key="roundabout", chapter=7, title="Chapter 7: Roundabouts",
    input_cls=RoundaboutInput, analyze=analyze, validate=validate, policy_cls=Chapter7Policy, registry=ch07_registry,
    classes=(("TW", "Two-wheeler"), ("AUTO", "Auto rickshaw"), ("SC", "Small car"), ("BC", "Big car"),
             ("LCV", "LCV / mini bus"), ("HV", "Heavy vehicle (bus, truck)"), ("CY", "Cycle"),
             ("CYR", "Cycle rickshaw"), ("ADV", "Animal drawn vehicle")),
    fields=(
        FieldSpec("diameter", "Central island diameter D", "number", "m", 50.0, help=FIELD_HELP["diameter"],
                  section="Geometry"),
        FieldSpec("approach_lanes", "Approach lanes", "int", "lanes", 2, section="Geometry"),
        FieldSpec("critical_gap", "Field critical gap (optional)", "number", "s", None, optional=True,
                  help=FIELD_HELP["critical_gap"], section="Geometry"),
        FieldSpec("flow_input", "Traffic given as", "select", default="classified", options=("classified", "pcu"),
                  labels={"classified": "Classified volume (veh/h)", "pcu": "Flow in PCU/h"}, section="Traffic"),
        *(FieldSpec(f"entry_{a}", f"Entry flow, arm {a}", "classes", "veh/h", help=FIELD_HELP["entry"], show_if=CL,
                    section="Entry flows") for a in _ARMS),
        *(FieldSpec(f"circ_{a}", f"Circulating flow at arm {a}", "classes", "veh/h", help=FIELD_HELP["circ"],
                    show_if=CL, section="Circulating flows") for a in _ARMS),
        *(FieldSpec(f"qe_{a}", f"Entry flow Qe{a}", "number", "PCU/h", None, optional=True, show_if=PC,
                    section="Flows in PCU") for a in _ARMS),
        *(FieldSpec(f"qc_{a}", f"Circulating flow Qc{a}", "number", "PCU/h", None, optional=True, show_if=PC,
                    section="Flows in PCU") for a in _ARMS),
        FieldSpec("approach_veh", "Total approach flow (for delay)", "number", "veh/h", None, optional=True,
                  show_if=PC, section="Flows in PCU"),
    ),
    presets=examples_ch07.PRESETS,
    preset_notes={"7.8.2": "The printed roundabout capacity 4663 is an arithmetic error (E7-08); the LOS is the same."},
    option_labels={"capacity_model": {"table_7_6": "Table 7.6 models as printed",
                                      "eq_from_table_7_6": "Eq 7.1-7.3, Table 7.6 Tc/Tf",
                                      "eq_from_table_7_5": "Eq 7.1-7.3, Table 7.5 Tc/Tf"},
                   "los_boundary": {"worse": "Worse LOS", "better": "Better LOS"}},
    method_notes=("Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 7 only. The entry-capacity form of Eq 7.1-7.3 "
                  "is printed in Chapter 7 (the chapter notes it was adopted from HCM 2010); its parameters are the "
                  "chapter's own.",
                  "Interpretation settings S7-1 to S7-3 are printed on the steps they affect; manual errata E7-01 to "
                  "E7-08 are listed by id and never corrected silently."),
    step_help="Chapter 7 steps R1-R7.",
))
