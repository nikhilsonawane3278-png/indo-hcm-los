"""Step E: Streamlit AppTest smoke tests for the home page and the Chapter 6 input page."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from indo_hcm.engine.policy import APPROVED_DEFAULT
from indo_hcm.services import history_service

APP = Path(__file__).resolve().parents[2] / "src" / "indo_hcm" / "app"
PAGE = str(APP / "pages" / "06_Signalized_Intersections.py")


@pytest.fixture
def page(db_path):
    at = AppTest.from_file(PAGE, default_timeout=60)
    at.run()
    assert not at.exception
    return at


def texts(elements):
    return " | ".join(e.value for e in elements)


def load(at, key):
    at.selectbox(key="preset_choice").set_value(key).run()
    at.button(key="btn_load_example").click().run()
    assert not at.exception


def metrics(at):
    return {m.label: m.value for m in at.metric}


def test_home_page_runs(db_path):
    at = AppTest.from_file(str(APP / "Home.py"), default_timeout=60).run()
    assert not at.exception
    assert "Indo-HCM 2017" in at.title[0].value


def test_blank_page_has_approved_defaults_and_inline_error(page):
    for key, value in APPROVED_DEFAULT.as_dict().items():
        assert page.selectbox(key=f"pol_{key}").value == value
    assert "Intersection name is required" in texts(page.error)
    assert page.button(key="btn_calculate").disabled


def test_effective_green_is_prefilled_as_G_minus_amber(page):
    assert page.number_input(key="ap0_g0_effective_green").value == 25.0 - 3.0
    page.number_input(key="ph0_green").set_value(40.0).run()
    page.button(key="btn_prefill_g").click().run()
    assert page.number_input(key="ap0_g0_effective_green").value == 37.0


def test_example_1_loads_and_reproduces(page):
    load(page, "6.10.1")
    assert page.selectbox(key="pol_volume_basis").value == "example_convention"
    assert "validation only" in texts(page.warning)
    page.button(key="btn_calculate").click().run()
    m = metrics(page)
    assert m["Intersection LOS (Table 6.7)"] == "C" and m["Intersection delay dI (s/PCU)"] == "47.7"
    assert "Saved as analysis #1" in texts(page.success)
    assert history_service.list_saved()[0]["los"] == "C"


def test_example_2_loads_and_reproduces(page):
    load(page, "6.10.2")
    assert page.number_input(key="ap1_g1_width").value == 2.5
    page.button(key="btn_calculate").click().run()
    m = metrics(page)
    assert m["Intersection LOS (Table 6.7)"] == "B" and m["Intersection delay dI (s/PCU)"] == "36.4"


def test_warnings_shown_inline_with_scope(page):
    load(page, "6.10.2")
    w = texts(page.warning)
    assert "cycle_sum" in w and "gw_sum" in w and "approach SB" in w


def test_settings_panel_reset_and_change_banner(page):
    load(page, "6.10.1")
    assert "Settings differ from the approved defaults" in texts(page.warning)
    page.button(key="btn_reset_policy").click().run()
    assert page.selectbox(key="pol_volume_basis").value == "eq_6_1"
    assert "Settings differ" not in texts(page.warning)


def test_calculated_lost_time_option(page):
    load(page, "6.10.2")
    assert not page.number_input(key="f_L").disabled
    page.selectbox(key="pol_lost_time").set_value("cycle_minus_effective_greens").run()
    assert page.number_input(key="f_L").disabled
    page.button(key="btn_calculate").click().run()
    assert metrics(page)["Lost time L (s)"] == "12"
    assert "C minus" in texts(page.caption) or "C -" in texts(page.caption)


def test_classified_volume_mode_and_pcu_validity_warning(page):
    load(page, "6.10.1")
    page.radio(key="ap0_volume_mode").set_value("classified").run()
    page.number_input(key="ap0_cls_T_CAR").set_value(500.0).run()
    page.number_input(key="ap0_cls_T_HCV").set_value(200.0).run()
    assert "pcu_validity" in texts(page.warning)
    page.button(key="btn_calculate").click().run()
    assert not page.exception and metrics(page)


def test_initial_queue_input_reaches_the_engine(page):
    load(page, "6.10.1")
    page.button(key="btn_calculate").click().run()
    before = metrics(page)["Intersection delay dI (s/PCU)"]
    page.number_input(key="ap3_g0_initial_queue").set_value(5.0).run()
    page.button(key="btn_calculate").click().run()
    assert float(metrics(page)["Intersection delay dI (s/PCU)"]) > float(before)


def test_error_blocks_calculation_until_fixed(page):
    load(page, "6.10.1")
    page.number_input(key="ap0_phf").set_value(0.0).run()
    assert "PHF must be > 0" in texts(page.error) and page.button(key="btn_calculate").disabled
    page.number_input(key="ap0_phf").set_value(0.9).run()
    assert not page.button(key="btn_calculate").disabled


def test_adding_a_phase_warns_inline(page):
    load(page, "6.10.1")
    page.number_input(key="f_nphases").set_value(5).run()
    assert "Phase P5 serves no movement group" in texts(page.warning)


def test_suggested_grouping_for_exclusive_right_phase(page):
    page.checkbox(key="ap0_exclusive_right_phase").check().run()
    page.button(key="btn_groups_0").click().run()
    assert page.number_input(key="ap0_ngroups").value == 2
    assert page.multiselect(key="ap0_g1_movements").value == ["R"]


def test_open_saved_analysis_restores_inputs(page):
    load(page, "6.10.2")
    page.button(key="btn_calculate").click().run()
    page.button(key="btn_blank").click().run()
    assert page.text_input(key="f_name").value == ""
    page.run()
    page.button(key="btn_open_saved").click().run()
    assert page.text_input(key="f_name").value == "Indo-HCM 2017 Example 6.10.2"
    assert page.selectbox(key="pol_volume_basis").value == "example_convention"
    assert "Opened saved analysis #1" in texts(page.info)
