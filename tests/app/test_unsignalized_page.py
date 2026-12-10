"""Chapter 8 Step E-G: AppTest for the unsignalized page (presets, check, calculate, read-back,
trace, charts, reports, saved analyses) and the home page link."""

from __future__ import annotations

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from indo_hcm.services import unsignalized as svc

APP = Path(__file__).resolve().parents[2] / "src" / "indo_hcm" / "app"
PAGE = str(APP / "pages" / "08_Unsignalized_Intersections.py")


@pytest.fixture
def page(db_path):
    at = AppTest.from_file(PAGE, default_timeout=120)
    at.run()
    assert not at.exception
    return at


def texts(elements):
    return " | ".join(str(e.value) for e in elements)


def load(at, key):
    at.selectbox(key="ch8_preset_choice").set_value(key).run()
    at.button(key="ch8_btn_load").click().run()
    assert not at.exception


def test_blank_page_blocks_calculation(page):
    assert "volumes_missing" in texts(page.error)
    assert page.button(key="ch8_btn_calc").disabled
    for spec in svc.setting_specs():
        if spec["key"] != "large_vehicle_classes":
            assert page.selectbox(key=f"ch8_set_{spec['key']}_1").value == spec["default"]


def test_example_8_6_2_loads_calculates_and_reads_back(page, db_path):
    load(page, "8.6.2")
    assert "E8-04" in texts(page.info)
    assert not page.button(key="ch8_btn_calc").disabled
    page.button(key="ch8_btn_calc").click().run()
    assert not page.exception
    m = {x.label: x.value for x in page.metric}
    assert m["Critical movement (highest v/c)"] == "8" and m["LOS of that movement (Table 8.9)"] == "F"
    saved = svc.list_saved()
    assert len(saved) == 1 and "Saved as analysis #" in texts(page.success)
    assert [t.label for t in page.tabs][:1] == ["Step-by-step calculation"]
    assert any("Movements" in t.label for t in page.tabs)
    page.button(key="ch8_btn_reports").click().run()
    assert not page.exception
    assert "indo_hcm_ch8_analysis_" in texts(page.caption)


def test_open_saved_analysis(page, db_path):
    aid = svc.calculate(svc.preset_form("8.6.1")).analysis_id
    page.run()
    page.selectbox(key="ch8_saved_choice").set_value(aid).run()
    page.button(key="ch8_btn_open").click().run()
    assert not page.exception
    assert f"Opened saved analysis #{aid}" in texts(page.info)
    assert {x.label: x.value for x in page.metric}["LOS of that movement (Table 8.9)"] == "F"


def test_three_legs_changes_volume_rows(page):
    load(page, "8.6.1")
    assert page.radio(key="ch8_legs_2").value == 3
    page.radio(key="ch8_legs_2").set_value(4).run()
    assert not page.exception


def test_home_page_links_chapter_8(db_path):
    at = AppTest.from_file(str(APP / "Home.py"), default_timeout=60).run()
    assert not at.exception
    assert "Chapter 8" in texts(at.markdown) or "ch08" in texts(at.markdown) or any(
        "Chapter 8" in str(e.proto) for e in at.get("page_link"))
