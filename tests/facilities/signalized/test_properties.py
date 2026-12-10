"""Monotonic properties of the Chapter 6 method (no example values involved)."""

from __future__ import annotations

import pytest

from indo_hcm.engine.facilities.signalized import analyze
from indo_hcm.engine.facilities.signalized import delay as dl
from indo_hcm.engine.facilities.signalized.calculate import bus_blockage_factor
from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.engine.trace import StepTrace
from indo_hcm.refdata import ch06_signalized as ch06

from .conftest import approach, intersection, replace_approach, replace_group

VOLUMES = [50.0 * k for k in range(1, 41)]   # 50 to 2000 PCU/h (X from about 0.04 to 1.76)
LOS_ORDER = "ABCDEF"


def _run(volume, policy=None, **ap):
    inp = replace_approach(intersection(), volumes_pcu={"T": volume}, **ap)
    return analyze(inp, policy or Chapter6Policy())


@pytest.mark.parametrize("policy", [Chapter6Policy(), Chapter6Policy(volume_basis="example_convention"),
                                    Chapter6Policy(los_boundary="better")], ids=["default", "S1-example", "S6-better"])
def test_delay_increases_and_los_never_improves_as_flow_rises(policy):
    rs = [_run(v, policy).groups[0] for v in VOLUMES]
    xs = [g.x for g in rs]
    ds = [g.delay for g in rs]
    assert xs == sorted(xs) and len(set(xs)) == len(xs)
    assert all(b > a for a, b in zip(ds, ds[1:]))
    ranks = [LOS_ORDER.index(g.los_delay) for g in rs]
    assert ranks == sorted(ranks)
    vc = [LOS_ORDER.index(g.los_vc_guide) for g in rs]
    assert vc == sorted(vc)


def test_capacity_and_sf_do_not_depend_on_flow():
    caps = {round(_run(v).groups[0].capacity, 9) for v in VOLUMES}
    assert len(caps) == 1


@pytest.mark.parametrize("X", [0.1 * k for k in range(0, 20)])
def test_d1_non_decreasing_and_d2_increasing_in_x(X):
    tr = StepTrace()
    s2 = (("S2", "delay_capacity=movement_group"),)
    d1a, d1b = dl.uniform_delay(tr, "g", 120, 30, X), dl.uniform_delay(tr, "g", 120, 30, X + 0.05)
    d2a = dl.incremental_delay(tr, "g", X + 0.01, 0.25, 900, s2, (), "")
    d2b = dl.incremental_delay(tr, "g", X + 0.06, 0.25, 900, s2, (), "")
    assert d1b >= d1a
    assert d2b > d2a


def test_delay_decreases_as_green_increases():
    ds = []
    for g in [20.0, 30.0, 40.0, 50.0, 60.0, 70.0]:
        inp = replace_group(intersection(), effective_green=g)
        ds.append(analyze(inp).groups[0].delay)
    assert all(b < a for a, b in zip(ds, ds[1:]))


def test_fbb_decreases_as_buses_increase_then_caps_at_200():
    vals = []
    for nB in range(0, 301, 25):
        a = approach(bus_stop_within_75m=True, buses_per_hour=float(nB))
        vals.append(bus_blockage_factor(StepTrace(), "g", a, a.groups[0], Chapter6Policy()))
    assert all(b <= a for a, b in zip(vals, vals[1:]))
    assert vals[8] == vals[-1]          # nB = 200 and nB = 300 give the same factor
    assert all(0 < v <= 1 for v in vals)


def test_fis_non_increasing_with_green_in_every_column():
    t = ch06.INITIAL_SURGE
    for col in t.columns:
        vals = [t.value(b.label, col) for b in t.bands]
        assert vals == sorted(vals, reverse=True)


def test_more_initial_queue_more_d3_while_defined():
    s2 = (("S2", "delay_capacity=movement_group"),)
    prev = -1.0
    for qb in [0, 2, 5, 10, 20]:          # t < T throughout for c = 900, X = 0.5
        tr = StepTrace()
        t = dl.queue_duration(tr, "g", qb, 0.25, 0.5, 900, s2, ())
        u = dl.demand_parameter(tr, "g", qb, 0.25, 0.5, 900, t)
        d3 = dl.initial_queue_delay(tr, "g", qb, u, t, 900, 0.25, s2, ())
        assert d3 > prev
        prev = d3
