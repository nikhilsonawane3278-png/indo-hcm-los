"""The Chapter 6 errata register: complete, well-formed, and kept separate from the data."""

from __future__ import annotations

import pytest

from indo_hcm.refdata import ch06_signalized as ch06
from indo_hcm.refdata import registry
from indo_hcm.refdata.errata import CH6_ERRATA, CLASSES

CHECKLIST_ERRATA = [f"E6-{n:02d}" for n in range(1, 12)]
RECHECK_ERRATA = [f"E6-{n:02d}" for n in range(12, 18)]


def test_all_eleven_checklist_errata_present_and_ordered():
    ids = [e.id for e in CH6_ERRATA]
    assert ids[:11] == CHECKLIST_ERRATA
    assert all(registry.ERRATA[i].found_in == "checklist" for i in CHECKLIST_ERRATA)


def test_step_a_recheck_errata_marked():
    assert [e.id for e in CH6_ERRATA][11:17] == RECHECK_ERRATA
    assert all(registry.ERRATA[i].found_in == "step-A recheck" for i in RECHECK_ERRATA)


@pytest.mark.parametrize("e", CH6_ERRATA, ids=lambda e: e.id)
def test_erratum_well_formed(e):
    assert e.classification in CLASSES
    assert e.title and e.description and e.software_handling
    for loc in e.locations:
        assert loc.chapter == 6 and loc.pdf_page == 219 + int(loc.manual_page.split("-")[1])


@pytest.mark.parametrize("e", CH6_ERRATA, ids=lambda e: e.id)
def test_erratum_affects_known_targets(e):
    for target in e.affects:
        if target.startswith("S"):
            assert 1 <= int(target[1:]) <= 12
        else:
            registry.get(target)


def test_settings_named_in_approval_are_linked_to_errata():
    linked = {t for e in CH6_ERRATA for t in e.affects if t.startswith("S")}
    assert {"S1", "S2", "S6", "S9", "S10", "S12"} <= linked


def test_data_is_stored_as_printed_not_corrected():
    # E6-12: Table 6.6 text is kept with its missing value
    assert ch06.FACTOR_RULES[0].text_as_printed.startswith("fbb = in any")
    # E6-10: the min width coefficient keeps the main-text value and cites the conflict
    assert ch06.RT_MIN_APPROACH_WIDTH.value == 7 and "E6-10" in ch06.RT_MIN_APPROACH_WIDTH.errata
    # E6-06: the 3 m Annexure value is stored but labelled as a hint
    assert "hint" in " ".join(ch06.RT_EXCLUSIVE_PHASE_WIDTH_HINT.notes) or "suggested" in " ".join(
        ch06.RT_EXCLUSIVE_PHASE_WIDTH_HINT.notes)


def test_step_b_errata_marked():
    later = [e for e in CH6_ERRATA][17:18]
    assert [e.id for e in later] == ["E6-18"]
    assert all(e.found_in == "step-B engine" for e in later)


def test_step_d_errata_marked():
    later = [e for e in CH6_ERRATA][18:]
    assert [e.id for e in later] == ["E6-19", "E6-20", "E6-21", "E6-22"]
    assert all(e.found_in == "step-D validation" for e in later)
