"""Step D: formal reproduction of Indo-HCM 2017 worked examples 6.10.1 and 6.10.2.

Every printed intermediate value is compared with the engine at the precision the manual printed
(half-up rounding of the unrounded engine value). A matching final LOS is never enough: each row
is its own test. Where the engine differs, the row names the erratum that explains it, the test is
marked ``erratum``, and it asserts the engine's value (so the software result is pinned too).
"""

from __future__ import annotations

import pytest

from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.refdata import registry

from .manual_examples import (
    EX2_RECONSTRUCTED,
    PRINTED_EX1,
    PRINTED_EX2,
    at_printed_precision,
    engine_value,
    run,
    same,
)

RESULTS = {"6.10.1": run("6.10.1"), "6.10.2": run("6.10.2")}
ROWS = PRINTED_EX1 + PRINTED_EX2


def _param(row):
    marks = [pytest.mark.erratum(row.erratum)] if row.erratum else []
    return pytest.param(row, marks=marks, id=f"{row.example}-{row.quantity}-{row.scope}")


@pytest.mark.parametrize("row", [_param(r) for r in ROWS])
def test_printed_value(row):
    got = at_printed_precision(engine_value(RESULTS[row.example], row), row.printed)
    if row.erratum is None:
        assert same(got, row.printed), f"{row.table} p. {row.page}: printed {row.printed}, engine {got}"
    else:
        # Manual error: the engine follows the printed equations; the printed figure does not.
        assert not same(got, row.printed)
        assert same(got, row.corrected)
        assert row.erratum in registry.ERRATA


def test_row_counts():
    assert len(PRINTED_EX1) == 54
    assert len(PRINTED_EX2) == 78


def test_every_discrepancy_is_a_registered_manual_erratum():
    flagged = [r for r in ROWS if r.erratum]
    assert {r.erratum for r in flagged} == {"E6-06", "E6-19", "E6-21"}
    assert len(flagged) == 7
    for r in ROWS:
        if r.input_note:
            assert r.input_note in registry.ERRATA


def test_reconstructed_inputs_all_cite_errata():
    for value, note in EX2_RECONSTRUCTED.values():
        assert note.startswith("E6-")
        assert note.split(":")[0] in registry.ERRATA


# --------------------------------------------------------------------------- delay components
@pytest.mark.parametrize("example", ["6.10.1", "6.10.2"])
def test_delay_components_consistent(example):
    # d1, d2, d3 are not printed; check they combine by Eq. 6.9 and d3 = 0 (no initial queue)
    for g in RESULTS[example].groups:
        assert g.d3 == 0 and g.t == 0 and g.u == 0
        assert g.delay == pytest.approx(0.9 * g.d1 + g.d2)


@pytest.mark.parametrize("example", ["6.10.1", "6.10.2"])
def test_xi_not_printed_and_not_computed(example):
    # Neither example gives the lost time L, so Eq. 6.8 is not evaluated (S4 user_input)
    assert RESULTS[example].intersection.critical_vc is None


@pytest.mark.parametrize("example", ["6.10.1", "6.10.2"])
def test_approach_delay_equals_eq_6_15(example):
    r = RESULTS[example]
    for a in r.approaches:
        gs = [g for g in r.groups if g.approach_id == a.approach_id]
        assert a.delay == pytest.approx(sum(g.delay * g.v for g in gs) / sum(g.v for g in gs))


# --------------------------------------------------------------------------- S1 and S2 side by side
SIDE_BY_SIDE = {
    # (example, S1, S2): (intersection delay at 0.1 s, intersection LOS)
    ("6.10.1", "example_convention", "movement_group"): ("47.7", "C"),
    ("6.10.1", "example_convention", "intersection"): ("41.0", "C"),
    ("6.10.1", "eq_6_1", "movement_group"): ("77.7", "D"),
    ("6.10.1", "eq_6_1", "intersection"): ("66.7", "D"),
    ("6.10.2", "example_convention", "movement_group"): ("36.4", "B"),
    ("6.10.2", "example_convention", "intersection"): ("32.1", "B"),
    ("6.10.2", "eq_6_1", "movement_group"): ("50.8", "C"),
    ("6.10.2", "eq_6_1", "intersection"): ("40.7", "C"),
}


@pytest.mark.parametrize("key", list(SIDE_BY_SIDE), ids=lambda k: "-".join(k))
def test_s1_s2_side_by_side(key):
    example, s1, s2 = key
    r = run(example, Chapter6Policy(volume_basis=s1, delay_capacity=s2))
    d, los = SIDE_BY_SIDE[key]
    assert at_printed_precision(r.intersection.delay, d) == d
    assert r.intersection.los == los


@pytest.mark.erratum("E6-01")
def test_only_example_convention_with_movement_group_capacity_reproduces_both():
    printed = {"6.10.1": "48", "6.10.2": "36"}
    for (example, s1, s2), (d, _) in SIDE_BY_SIDE.items():
        reproduces = at_printed_precision(float(d), "48") == printed[example]
        assert reproduces == (s1 == "example_convention" and s2 == "movement_group"), (example, s1, s2)


def test_example_runs_record_the_example_convention():
    for r in RESULTS.values():
        assert r.trace.settings_used()["S1"] == "volume_basis=example_convention"
        assert "E6-01" in r.errata_cited


@pytest.mark.erratum("E6-07")
def test_example_2_with_inputs_as_stated_does_not_reproduce():
    """Table 6.13 taken literally (no EB/WB swap, printed nB and bus bays, 3.5 m right-turn width,
    exclusive right-turn lanes present, right-turn shares 0.2/0.22) gives a different answer."""
    import dataclasses as dc

    from indo_hcm.engine.facilities.signalized import analyze

    from .manual_examples import EXAMPLE_POLICY, example_2
    aps = []
    for a in example_2().approaches:
        if a.id == "EB":
            a = dc.replace(a, volumes_pcu={"T": 658.0}, buses_per_hour=150.0, bus_bay=True, flare_effect=True,
                           surge_level="HIGH")
        elif a.id == "WB":
            a = dc.replace(a, volumes_pcu={"T": 795.0}, buses_per_hour=145.0, flare_effect=False, surge_level=None)
        else:
            demand, share = (1456.0, 0.2) if a.id == "SB" else (1250.0, 0.22)
            a = dc.replace(a, volumes_pcu={"T": demand * (1 - share), "R": demand * share}, exclusive_right_lane=True,
                           groups=tuple(dc.replace(g, width=3.5) if g.id.endswith("RT") else g for g in a.groups))
        aps.append(a)
    r = analyze(dc.replace(example_2(), approaches=tuple(aps)), EXAMPLE_POLICY)
    assert at_printed_precision(r.intersection.delay, "46.8") == "46.8" and r.intersection.los == "C"
