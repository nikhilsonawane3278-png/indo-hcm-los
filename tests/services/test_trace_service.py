"""Step F: trace presentation and chart data (services layer). Nothing here may recalculate."""

from __future__ import annotations

import copy
import re

import pytest

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.policy import DESCRIPTIONS
from indo_hcm.refdata import registry
from indo_hcm.services import analysis_service as A
from indo_hcm.services import examples, history_service
from indo_hcm.services import trace_service as T

ALL_STEPS = [f"B{i}" for i in range(1, 24)]


def custom_form():
    """Classified volumes (B2, B3), an initial queue (d3 > 0), a lost time (B14) and bus stops."""
    f = copy.deepcopy(examples.preset_form("6.10.1")["form"])
    f["name"] = "Custom case"
    a = f["approaches"][0]
    a["volume_mode"] = "classified"
    a["volumes_classified"]["T"].update({"CAR": 400.0, "TW": 500.0, "BUS": 20.0})
    f["approaches"][3]["groups"][0]["initial_queue"] = 10.0
    f["lost_time"] = 12.0
    return f


CASES = {
    "6.10.1": lambda: (examples.preset_form("6.10.1")["form"], examples.EXAMPLE_POLICY.as_dict()),
    "6.10.2": lambda: (examples.preset_form("6.10.2")["form"], examples.EXAMPLE_POLICY.as_dict()),
    "custom": lambda: (custom_form(), None),
    "custom-alt-settings": lambda: (custom_form(), {"lost_time": "cycle_minus_effective_greens",
                                                    "delay_capacity": "intersection", "los_boundary": "better",
                                                    "effective_green": "G_minus_amber"}),
}


@pytest.fixture(scope="module")
def runs():
    return {k: A.calculate(*make(), save=False) for k, make in CASES.items()}


def test_all_cases_calculate(runs):
    assert all(o.ok for o in runs.values())


def test_custom_case_executes_every_step_b1_to_b23(runs):
    assert T.step_ids(runs["custom"].steps) == ALL_STEPS


@pytest.mark.parametrize("case", CASES)
def test_every_step_has_a_full_manual_citation(runs, case):
    for s in T.present(runs[case].steps):
        for unit in s["units"]:
            for step in unit["steps"]:
                src = step["source"]
                assert src["document"] == "Indo-HCM 2017 (CSIR-CRRI)" and src["chapter"] == "6"
                assert src["section"] and src["item"] and re.fullmatch(r"6-\d+|6G?-\d+", src["page"]), src


@pytest.mark.parametrize("case", CASES)
def test_present_keeps_every_step_once_in_order(runs, case):
    steps = runs[case].steps
    cats = T.present(steps)
    assert [c["key"] for c in cats] == ["intersection", "phase", "approach", "group"]
    seqs = [s["seq"] for c in cats for u in c["units"] for s in u["steps"]]
    assert sorted(seqs) == [s["seq"] for s in steps]
    for c in cats:
        for u in c["units"]:
            assert all(s["scope"] == u["scope"] and s["category"] == c["key"] for s in u["steps"])
            assert [s["seq"] for s in u["steps"]] == sorted(s["seq"] for s in u["steps"])


@pytest.mark.parametrize("case", CASES)
def test_settings_and_errata_disclosures_have_text(runs, case):
    for c in T.present(runs[case].steps):
        for u in c["units"]:
            for s in u["steps"]:
                assert [t["id"] for t in s["settings_text"]] == [sid for sid, _ in s["settings"]]
                for t in s["settings_text"]:
                    assert t["description"] == DESCRIPTIONS[t["id"]] and t["value"]
                assert [e["id"] for e in s["errata_text"]] == list(s["erratum_ids"])
                for e in s["errata_text"]:
                    assert e["title"] and e["description"] and e["handling"]


def test_example_1_discloses_s1_and_e6_01(runs):
    b4 = next(s for s in runs["6.10.1"].steps if s["step_id"] == "B4")
    p = T.present_step(b4)
    assert p["settings_text"][0]["value"] == "example_convention" and p["errata_text"][0]["id"] == "E6-01"


def test_formulas_are_latex_except_plain_sentences(runs):
    kinds = {s["step_id"]: T.present_step(s)["formula_kind"] for s in runs["custom"].steps}
    assert kinds["B1"] == "text" and kinds["B22"] == "text"
    for sid in ("B6", "B7", "B10", "B12", "B15", "B16", "B19", "B21"):
        assert kinds[sid] == "latex"


def test_split_source_rejects_non_citations():
    with pytest.raises(T.SourceFormatError):
        T.split_source("user input")
    assert T.split_source(registry.get("R6-02").source.cite())["item"] == "Table 6.3"


def test_unknown_scope_rejected():
    with pytest.raises(ValueError):
        T.category_of("corridor X")


def test_saved_trace_equals_unsaved_trace(db_path):
    form, policy = CASES["6.10.2"]()
    unsaved = A.calculate(form, policy, save=False)
    saved = A.calculate(form, policy)
    rec = history_service.open_saved(saved.analysis_id)
    assert rec["steps"] == unsaved.steps == saved.steps
    assert rec["outputs"] == unsaved.summary


def test_stored_trace_equals_engine_trace(db_path):
    form, policy = CASES["custom"]()
    rec = history_service.open_saved(A.calculate(form, policy).analysis_id)
    from indo_hcm.services.signalized_form import build_input
    res = analyze(build_input(form))
    assert [(s["step_id"], s["scope"], s["result"]) for s in rec["steps"]] == \
           [(s.step_id, s.scope, list(s.result) if isinstance(s.result, tuple) else s.result)
            for s in res.trace.steps]


# --- chart data -----------------------------------------------------------------------------

@pytest.mark.parametrize("case", CASES)
def test_delay_terms_add_up_to_stored_delay(runs, case):
    data = T.chart_data(runs[case].summary)
    assert data["breakdown_available"]
    for g in data["groups"]:
        assert g["d1_adjusted"] + g["d2"] + g["d3"] == g["delay"]


def test_custom_case_has_initial_queue_delay(runs):
    d3 = {g["group"]: g["d3"] for g in T.chart_data(runs["custom"].summary)["groups"]}
    assert d3["EB"] > 0 and d3["SB"] == 0


def test_bands_are_the_printed_tables():
    data = T.chart_data(A.calculate(*CASES["6.10.1"](), save=False).summary)
    for key, rid in (("delay_bands", "R6-14"), ("vc_bands", "R6-15")):
        t = registry.get(rid)
        assert [(b["label"], b["lower"], b["upper"], b["printed"]) for b in data[key]["bands"]] == \
               [(b.label, b.lower, b.upper, b.printed) for b in t.bands]
        assert data[key]["source"] == t.source.cite()
    assert data["delay_bands"]["table"] == "Table 6.7" and data["vc_bands"]["table"] == "Table 6.8"


def test_record_saved_before_step_f_has_no_breakdown(runs):
    outputs = copy.deepcopy(runs["6.10.1"].summary)
    for g in outputs["groups"]:
        g.pop("d1_adjusted")
    assert not T.chart_data(outputs)["breakdown_available"]
