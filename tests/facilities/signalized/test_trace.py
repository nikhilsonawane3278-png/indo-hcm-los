"""StepTrace completeness: every result is traceable to inputs, formula, values, units and a source."""

from __future__ import annotations

import re

import pytest

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.policy import Chapter6Policy, SETTING_IDS
from indo_hcm.refdata import registry

from .conftest import approach, group, intersection, two_approach
from indo_hcm.engine.facilities.signalized.inputs import Phase


def rich_case():
    """Classified volumes, bus blockage, RT phase without RT lane (fbr), surge, initial queue, XI."""
    nb = approach(
        id="NB", width=10.5, volumes_pcu=None,
        volumes_classified={"L": {"CAR": 60, "TW": 100}, "T": {"CAR": 400, "TW": 300, "BUS": 20, "HCV": 10},
                            "R": {"CAR": 50, "AUTO": 20}},
        exclusive_right_phase=True, bus_stop_within_75m=True, buses_per_hour=60.0, anticipation_effect=True,
        groups=(group(id="NB", movements=("L", "T"), width=10.5, bus_blockage_applies=True, initial_queue=5.0),
                group(id="NB-R", movements=("R",), width=3.0, phases=("P3",), g=12.0, bus_blockage_applies=False)))
    eb = approach(id="EB", groups=(group(id="EB", phases=("P2",), g=40.0),), volumes={"T": 900.0},
                  flare_effect=True, surge_level="HIGH")
    phases = (Phase("P1", 33.0, 3.0), Phase("P2", 43.0, 3.0), Phase("P3", 15.0, 3.0))
    return intersection(approaches=(nb, eb), phases=phases, C=100.0, lost_time=9.0)


@pytest.fixture(scope="module")
def result():
    return analyze(rich_case())


def test_every_checklist_step_appears(result):
    ids = {s.step_id for s in result.trace.steps}
    assert ids == {f"B{n}" for n in range(1, 24)}


@pytest.mark.parametrize("attr", ["step_id", "name", "scope", "reference", "formula", "substituted", "unit", "source"])
def test_every_step_has_required_text(result, attr):
    for s in result.trace.steps:
        assert getattr(s, attr), f"step {s.seq} {s.step_id} missing {attr}"


def test_every_step_cites_the_manual_with_a_page(result):
    for s in result.trace.steps:
        assert s.source.startswith("Indo-HCM 2017 (CSIR-CRRI), Ch. 6"), s
        assert re.search(r"p\. 6-\d+$", s.source), s.source


def test_every_step_has_a_result(result):
    for s in result.trace.steps:
        assert s.result is not None, s


def test_every_input_has_unit_and_origin(result):
    for s in result.trace.steps:
        for i in s.inputs:
            assert i.unit and i.origin, (s.step_id, i)


def test_referenced_data_and_errata_exist(result):
    for s in result.trace.steps:
        for rid in s.refdata_ids:
            registry.get(rid)
        for e in s.errata:
            assert e in registry.ERRATA


def test_settings_recorded_are_real_and_match_policy(result):
    pol = result.policy.as_dict()
    for s in result.trace.steps:
        for sid, opt in s.settings:
            name, _, value = opt.partition("=")
            assert SETTING_IDS[name] == sid and pol[name] == value


def test_steps_are_numbered_in_order(result):
    assert [s.seq for s in result.trace.steps] == list(range(1, len(result.trace.steps) + 1))


def test_final_results_equal_trace_values(result):
    for g in result.groups:
        steps = result.trace.for_scope(f"group {g.group_id}")
        last = {s.name: s.result for s in steps}
        assert last["Control delay d"] == g.delay
        assert last["Capacity c"] == g.capacity
        assert last["Degree of saturation X"] == g.x
        assert last["Saturation flow SF"] == g.sf
        assert last["LOS by control delay"] == g.los_delay
    i = [s for s in result.trace.steps if s.step_id == "B21"][0]
    assert i.result == result.intersection.delay


def test_numbers_in_substituted_text_reproduce_result(result):
    # B10: product of the substituted factors equals SF
    for s in result.trace.steps:
        if s.step_id == "B10":
            nums = [float(x) for x in re.findall(r"[-\d.]+", s.substituted.split("=")[0])]
            prod = 1.0
            for n in nums:
                prod *= n
            assert prod == pytest.approx(s.result, rel=1e-8)


def test_result_carries_method_version_settings_and_errata(result):
    assert result.method.startswith("Indo-HCM 2017, Chapter 6")
    assert result.refdata_version == registry.REFDATA_VERSION
    assert result.errata_cited == sorted(result.errata_cited)
    assert {"E6-02", "E6-11"} <= set(result.errata_cited)
    assert set(result.interpretations) <= {f"S{n}" for n in range(1, 13)}


def test_policy_options_appear_in_trace_when_changed():
    r = analyze(two_approach(lost_time=12.0), Chapter6Policy(volume_basis="example_convention",
                                                            delay_capacity="intersection", los_boundary="better"))
    used = r.trace.settings_used()
    assert used["S1"] == "volume_basis=example_convention"
    assert used["S2"] == "delay_capacity=intersection"
    assert used["S6"] == "los_boundary=better"
