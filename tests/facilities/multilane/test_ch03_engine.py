"""Chapter 3 engine: settings S3-1 to S3-8, validation, boundaries and trace completeness."""

from __future__ import annotations

from dataclasses import replace

import pytest

from indo_hcm.engine.facilities.multilane import analyze
from indo_hcm.engine.facilities.multilane.inputs import MultilaneInput, validate
from indo_hcm.engine.facilities.multilane.policy import APPROVED_DEFAULT, Chapter3Policy
from indo_hcm.engine.validation import CalculationError, InputError
from indo_hcm.services import examples_ch03 as ex

FOUR, SIX = ex.FOUR, ex.SIX


def base(**kw):
    d = dict(name="t", highway_type=FOUR, volumes={"SC": 1000}, sms=60, vos_base=90)
    d.update(kw)
    return MultilaneInput(**d)


def codes(inp, pol=APPROVED_DEFAULT):
    return {i.code for i in validate(inp, pol)}


def test_policy_options_and_ids():
    p = Chapter3Policy()
    assert p.changed_from_default() == {} and len(p.SETTING_IDS) == 8
    assert set(p.SETTING_IDS.values()) == {f"S3-{n}" for n in range(1, 9)}
    with pytest.raises(ValueError):
        Chapter3Policy(flow_method="x")


def test_cars_only_base_section():
    r = analyze(base())
    v = r.values
    assert v["se"] == pytest.approx(1 + 59.8 / 1000)
    assert v["c"] == 30 * 90 + 1540 and v["cadj"] == v["c"]
    assert v["density"] == pytest.approx(v["q"] / 60)
    assert r.los == v["los_density"]


@pytest.mark.parametrize("field,value,code", [
    ("highway_type", "EIGHT", "highway_type"), ("terrain", "mountainous", "terrain"), ("vos_base", 0, "vos_base"),
    ("sms", 0, "sms"), ("iri", -1, "iri"), ("curvature", -1, "curvature"), ("median", -1, "median"),
    ("volumes", {"SC": -5}, "volume_negative"), ("volumes", {"MB": 10}, "vehicle_class"),
    ("volumes", {}, "volumes_missing"), ("site_pcu", {"SC": 0}, "site_pcu_value"),
    ("site_pcu", {"XX": 1}, "site_pcu_key")])
def test_input_errors(field, value, code):
    assert code in codes(base(**{field: value}))
    with pytest.raises(InputError):
        analyze(base(**{field: value}))


def test_planning_errors():
    p = dict(analysis="planning", aadt=0, k_factor=2, d_factor=None, composition={"SC": 50}, target_los="F")
    assert {"aadt", "k_factor", "d_factor", "composition_total", "target_los"} <= codes(base(**p))


def test_pcu_flow_input_needs_value():
    assert "flow_pcu" in codes(base(flow_input="pcu", flow_pcu=None))


def test_warnings():
    assert "sms_missing" in codes(base(sms=None))
    assert "gradient_negative" in codes(base(gradient=-2))
    assert "median_six" in codes(base(highway_type=SIX, median=1))


def test_no_sms_uses_vc_los():
    r = analyze(base(sms=None))
    assert r.values["density"] is None and r.los == r.values["los_vc"]


def test_los_measure_setting():
    r = analyze(ex.example_2(), Chapter3Policy(los_measure="vc"))
    assert r.los == "D" and r.values["los_density"] == "C"


@pytest.mark.parametrize("iri,option,used", [(2.7, "full_above_threshold", 0), (2.0, "excess_over_threshold", 0),
                                             (3.6, "full_above_threshold", 3.6),
                                             (3.6, "excess_over_threshold", 3.6 - 2.7)])
def test_iri_term(iri, option, used):
    r = analyze(base(iri=iri), Chapter3Policy(iri_term=option))
    assert r.values["vos_adj"] == pytest.approx(90 - 4.7 * used)


def test_vos_range_warn_and_block():
    r = analyze(base(vos_base=60))
    assert "vos_range" in {i.code for i in r.issues} and r.values["c"] == 30 * 60 + 1540
    with pytest.raises(CalculationError):
        analyze(base(vos_base=60), Chapter3Policy(vos_range="block"))
    assert "vos_range" not in {i.code for i in analyze(base(vos_base=70)).issues}


def test_shoulder_median_rule():
    assert analyze(base()).values["cadj"] == analyze(base()).values["c"]
    always = analyze(base(), Chapter3Policy(shoulder_median="always")).values
    assert always["cadj"] == always["c"] + 74  # Eq 3.13 at the base median (E3-01)
    narrow = analyze(base(median=2.0)).values
    assert narrow["cadj"] == narrow["c"]  # Eq 3.14 with PSW 0, UPSW 0
    wide = analyze(base(paved_shoulder=2.5, unpaved_shoulder=1)).values
    assert wide["cadj"] == wide["c"] + 188 * 1 + 170 * 1 + 74
    six = analyze(base(highway_type=SIX, paved_shoulder=2.0, unpaved_shoulder=1)).values
    assert six["cadj"] == pytest.approx(six["c"] + 153 * 0.5 + 64)


def test_tt_rule():
    small = analyze(base(volumes={"SC": 990, "TT": 10}))
    assert small.values["se"] == pytest.approx(1 + 59.8 / 1000)  # TT stays in N
    big = analyze(base(volumes={"SC": 950, "TT": 50}))
    assert big.values["q"] == pytest.approx((1 + 59.8 / 950) * 950 + 50 * 6.2)
    assert "tt_significant" in {i.code for i in big.issues}
    assert analyze(base(volumes={"SC": 950, "TT": 50}), Chapter3Policy(flow_method="pcu")).values["q"] \
        == pytest.approx(950 + 50 * 6.2)


@pytest.mark.parametrize("density,worse,better", [(18.5, "B", "A"), (27.5, "C", "B"), (90, "E", "E"),
                                                  (90.01, "F", "F"), (18, "A", "A")])
def test_density_band_gaps(density, worse, better):
    inp = base(volumes={}, flow_input="pcu", flow_pcu=density * 50, sms=50)
    assert analyze(inp).values["los_density"] == worse
    assert analyze(inp, Chapter3Policy(los_boundary="better")).values["los_density"] == better


def test_trace_is_complete_and_cited():
    r = analyze(ex.example_1())
    ids = [s.step_id for s in r.trace.steps]
    assert ids == ["M1", "M3", "M4", "M5", "M6", "M7", "M8", "M9", "M10", "M11", "M12", "M13"]
    for s in r.trace.steps:
        assert s.source.startswith("Indo-HCM 2017 (CSIR-CRRI), Ch. 3")
    assert r.trace.settings_used().keys() >= {"S3-1", "S3-3", "S3-5", "S3-7", "S3-8"}
    assert [s.step_id for s in r.trace.steps if s.is_final] == ["M8", "M11"]


def test_monotonic_in_flow():
    los = [analyze(base(volumes={"SC": n})).values["density"] for n in (500, 1000, 2000, 3000)]
    assert los == sorted(los)


def test_planning_target_met():
    r = analyze(replace(ex.example_3(ex.FOUR), aadt=5000, target_los="C"))
    assert r.values["meets_target"] is True
