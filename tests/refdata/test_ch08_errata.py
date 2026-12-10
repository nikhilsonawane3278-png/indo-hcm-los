from __future__ import annotations

import pytest

from indo_hcm.refdata import ch08_registry as registry
from indo_hcm.refdata.ch08_errata import CH8_ERRATA, CLASSES

SETTINGS = {f"S8-{n}" for n in range(1, 15)}


def test_ids_are_e8_01_to_e8_28_in_order():
    assert [e.id for e in CH8_ERRATA] == [f"E8-{n:02d}" for n in range(1, 29)]


def test_checklist_items_and_recheck_items():
    assert all(e.found_in == "checklist" for e in CH8_ERRATA[:23])
    assert all(e.found_in == "step-A recheck" for e in CH8_ERRATA[23:26])
    assert all(e.found_in == "step-D validation" for e in CH8_ERRATA[26:])


@pytest.mark.parametrize("e", CH8_ERRATA, ids=lambda e: e.id)
def test_each_erratum_is_complete(e):
    assert e.classification in CLASSES
    assert e.title and e.description and e.software_handling
    for loc in e.locations:
        assert loc.chapter == 8 and loc.manual_page.startswith("8-")


@pytest.mark.parametrize("e", CH8_ERRATA, ids=lambda e: e.id)
def test_affected_items_exist(e):
    for target in e.affects:
        if target.startswith("S8-"):
            assert target in SETTINGS
        else:
            registry.get(target)


def test_material_example_errata_recorded():
    assert "LOS D" in registry.erratum("E8-11").description
    assert "LOS F" in registry.erratum("E8-12").description


def test_every_erratum_is_cited_by_refdata_or_is_about_a_worked_example():
    cited = {eid for item in registry.all_items().values() for eid in getattr(item, "errata", ())}
    for e in CH8_ERRATA:
        about_example = any((loc.section or "").startswith("8.6") for loc in e.locations)
        assert e.id in cited or about_example, e.id
