"""Chapter 10 (travel time reliability): form fields and presets for the shared services."""

from __future__ import annotations

from indo_hcm.engine.facilities.reliability import analyze
from indo_hcm.engine.facilities.reliability.inputs import FIELD_HELP, ReliabilityInput, validate
from indo_hcm.engine.facilities.reliability.policy import Chapter10Policy
from indo_hcm.refdata import ch10_registry
from indo_hcm.refdata.ch10_reliability import CORRIDORS
from indo_hcm.services import examples_ch10
from indo_hcm.services.facilities import FacilitySpec, FieldSpec, register

PRIV = {"los_table": ("private_tt", "private_ttr")}
SAMP = {"data_mode": ("samples",)}
SUMM = {"data_mode": ("summary",)}

SPEC = register(FacilitySpec(
    key="reliability", chapter=10, title="Chapter 10: Travel Time Reliability",
    input_cls=ReliabilityInput, analyze=analyze, validate=validate, policy_cls=Chapter10Policy,
    registry=ch10_registry,
    fields=(
        FieldSpec("los_table", "LOS table", "select", default="private_ttr",
                  options=("private_ttr", "private_tt", "brts", "bus", "two_wheeler", "car_4lane"),
                  labels={"private_ttr": "Private vehicles, reliability (Tables 10.2, 10.3)",
                          "private_tt": "Private vehicles, travel time (Table 10.1)", "brts": "BRTS (Table 10.4)",
                          "bus": "Normal buses (Table 10.5)", "two_wheeler": "Two-wheelers (Table 10.6)",
                          "car_4lane": "Cars, four-lane divided urban road (Table 10.7)"},
                  help=FIELD_HELP["los_table"], section="Corridor"),
        FieldSpec("corridor", "Corridor", "select", default="INTERRUPTED", options=CORRIDORS,
                  labels={c: c.title() for c in CORRIDORS}, show_if=PRIV, section="Corridor"),
        FieldSpec("length_km", "Segment length", "number", "km", None, optional=True, help=FIELD_HELP["length_km"],
                  section="Corridor"),
        FieldSpec("free_flow", "Free-flow travel time (segment)", "number", "min", None, optional=True,
                  help=FIELD_HELP["free_flow"], section="Corridor"),
        FieldSpec("data_mode", "Field data given as", "select", default="samples", options=("samples", "summary"),
                  labels={"samples": "Travel-time samples", "summary": "Summary statistics"}, section="Field data"),
        FieldSpec("samples", "Travel times by period", "text", "min", "", help=FIELD_HELP["samples"], show_if=SAMP,
                  section="Field data"),
        *(FieldSpec(k, lab, "number", "min", None, optional=True, help=FIELD_HELP["summary"], show_if=SUMM,
                    section="Field data")
          for k, lab in (("avg", "Average travel time"), ("sd", "Standard deviation"), ("t10", "10th percentile"),
                         ("t90", "90th percentile"), ("t95", "95th percentile"))),
    ),
    presets=examples_ch10.PRESETS,
    preset_notes={"10.17.2": "The printed PT and PTI use the example's own conventions (T90 - T10 and a per-km / "
                             "segment ratio, E10-01, E10-02). Choose S10-1 't90_t10' and S10-2 'example_10_17_2' "
                             "to reproduce the printed table; the defaults follow Sec. 10.3 and Eq 10.5."},
    option_labels={"pt_definition": {"by_table": "By table (T95 for 10.2; T90-T10 for 10.5-10.7)",
                                     "t95": "95th percentile everywhere", "t90_t10": "T90 - T10 everywhere"},
                   "pti_basis": {"eq_10_5": "Eq 10.5 (same basis)", "example_10_17_2": "Example 10.17.2 ratio"},
                   "sd": {"sample": "Sample (n - 1)", "population": "Population (n)"},
                   "percentile": {"linear": "Linear interpolation", "nearest_rank": "Nearest rank"},
                   "measures": {"recommended": "Recommended measures", "all": "All measures"},
                   "los_boundary": {"worse": "Worse LOS", "better": "Better LOS"}},
    method_notes=("Calculated with Indo-HCM 2017 (CSIR-CRRI), Chapter 10 only, from field travel-time data; the "
                  "chapter has no predictive model and no LOS F.",
                  "Interpretation settings S10-1 to S10-6 are printed on the steps they affect; manual errata E10-01 "
                  "to E10-10 are listed by id and never corrected silently."),
    step_help="Chapter 10 steps T1-T4.",
))
