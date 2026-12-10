"""Step F: AppTest checks of the step-by-step view and the Plotly charts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

PAGE = str(Path(__file__).resolve().parents[2] / "src" / "indo_hcm" / "app" / "pages"
           / "06_Signalized_Intersections.py")


def texts(elements):
    return " | ".join(e.value for e in elements)


def step_expanders(at):
    return [e for e in at.expander if e.label.startswith("B") and " · " in e.label]


def figures(at):
    return [json.loads(el.proto.spec) for el in at.get("plotly_chart")]


@pytest.fixture
def page(db_path):
    at = AppTest.from_file(PAGE, default_timeout=90)
    at.run()
    return at


def run_example(at, key):
    at.selectbox(key="preset_choice").set_value(key).run()
    at.button(key="btn_load_example").click().run()
    at.button(key="btn_calculate").click().run()
    assert not at.exception
    return at


@pytest.mark.parametrize("key,steps", [("6.10.1", 91), ("6.10.2", 127)])
def test_every_stored_step_has_an_expander(page, key, steps):
    from indo_hcm.services import history_service
    run_example(page, key)
    stored = history_service.open_saved(1)["steps"]
    assert len(stored) == steps
    assert len(step_expanders(page)) == steps
    labels = [t.label for t in page.tabs]
    assert "Step-by-step calculation" in labels and "Charts" in labels
    assert any(lbl.startswith("Movement groups (") for lbl in labels)
    assert any(lbl.startswith("Intersection (") for lbl in labels)


def test_step_content_latex_source_and_disclosures(page):
    run_example(page, "6.10.1")
    assert len(page.latex) > 50
    assert any(r"f_{bb}" in x.value for x in page.latex)
    md = texts(page.markdown)
    assert "Indo-HCM 2017 (CSIR-CRRI) · Chapter 6 · Section 6.6.1 · Equation 6.4 · page 6-10" in md
    assert "| Input | Value | Unit | Origin |" in md
    info = texts(page.info)
    assert "S1 volume_basis = example_convention" in info and "S2 delay_capacity = movement_group" in info
    warn = texts(page.warning)
    assert "E6-01: Example 1 uses demand x PHF" in warn and "Software handling" in warn
    assert "= 37.96875" not in texts(page.code)  # substituted lines are the stored strings
    assert any("0.9 x" in c.value for c in page.code)


def test_final_only_and_step_filter(page):
    run_example(page, "6.10.1")
    all_n = len(step_expanders(page))
    page.toggle(key="trace_final").set_value(True).run()
    final = step_expanders(page)
    assert 0 < len(final) < all_n and all("final output" in e.label for e in final)
    page.toggle(key="trace_final").set_value(False).run()
    page.multiselect(key="trace_ids").set_value(["B19"]).run()
    assert len(step_expanders(page)) == 4 and all(e.label.startswith("B19") for e in step_expanders(page))


@pytest.mark.parametrize("key", ["6.10.1", "6.10.2"])
def test_two_plotly_figures_with_bands(page, key):
    run_example(page, key)
    delay, vc = figures(page)
    names = [t.get("name") for t in delay["data"] if t["type"] == "bar"]
    assert names == ["0.9 d1 (uniform)", "d2 (incremental)", "d3 (initial queue)"]
    assert len(delay["layout"]["shapes"]) == 6 and len(vc["layout"]["shapes"]) == 6
    assert [a["text"].strip() for a in delay["layout"]["annotations"]] == [f"LOS {x}" for x in "ABCDEF"]
    assert delay["layout"]["shapes"][1]["y0"] == 20 and delay["layout"]["shapes"][5]["y0"] == 130
    assert vc["layout"]["shapes"][1]["y0"] == 0.46 and vc["layout"]["shapes"][0]["y1"] == 0.45  # gap kept
    assert "Table 6.7" in texts(page.caption) and "Table 6.8" in texts(page.caption)


def test_delay_bars_are_the_stored_terms(page):
    from indo_hcm.services import history_service
    run_example(page, "6.10.2")
    groups = history_service.open_saved(1)["outputs"]["groups"]
    delay, _ = figures(page)
    bars = {t["name"]: t["y"] for t in delay["data"] if t["type"] == "bar"}
    assert bars["0.9 d1 (uniform)"] == [g["d1_adjusted"] for g in groups]
    assert bars["d2 (incremental)"] == [g["d2"] for g in groups]


def test_custom_case_with_initial_queue(page):
    page.text_input(key="f_name").set_value("Custom").run()
    page.number_input(key="ap0_g0_initial_queue").set_value(5.0).run()
    for j in range(4):
        page.number_input(key=f"ap{j}_vol_T").set_value(500.0).run()
    page.number_input(key="f_L").set_value(12.0).run()
    page.button(key="btn_calculate").click().run()
    assert not page.exception
    delay, vc = figures(page)
    d3 = next(t for t in delay["data"] if t.get("name") == "d3 (initial queue)")["y"]
    assert d3[0] > 0
    assert any(e.label.startswith("B18") for e in step_expanders(page))
    assert any(e.label.startswith("B14") and "= -" not in e.label for e in step_expanders(page))


def test_blank_approach_without_volume_blocks_calculation(page):
    page.text_input(key="f_name").set_value("Custom").run()
    assert "vol_zero" in texts(page.error) and page.button(key="btn_calculate").disabled


def test_unsaved_run_shows_trace_and_charts(page):
    page.checkbox(key="save_flag").uncheck().run()
    run_example(page, "6.10.1")
    assert "Not saved" in texts(page.caption)
    assert len(step_expanders(page)) == 91 and len(figures(page)) == 2


def test_opened_analysis_shows_stored_result_without_recalculating(page):
    run_example(page, "6.10.1")
    page.button(key="btn_blank").click().run()
    assert not step_expanders(page)
    page.run()
    page.button(key="btn_open_saved").click().run()
    assert "Showing the stored result of analysis #1" in texts(page.info)
    assert len(step_expanders(page)) == 91 and len(figures(page)) == 2
