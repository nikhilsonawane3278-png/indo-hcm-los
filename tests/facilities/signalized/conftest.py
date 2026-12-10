"""Input builders for Chapter 6 engine tests.

The base case is deliberately simple so that hand-worked values are easy to check:
one approach, w = 7 m, one shared L+T+R group, one phase G = 33 s, amber 3 s, C = 120 s,
g = 30 s (g/C = 0.25), V = 648 PCU/h, PHF = 0.9 (v = 720 PCU/h by Eq. 6.1).
  USF0 = 1140 - 60 x 7 = 720;  SF = 7 x 720 = 5040;  c = 5040 x 30/120 = 1260;  X = 720/1260 = 0.5714...
"""

from __future__ import annotations

import dataclasses as dc

import pytest

from indo_hcm.engine.facilities.signalized.inputs import (
    ApproachInput,
    MovementGroupInput,
    Phase,
    SignalizedInput,
)
from indo_hcm.engine.policy import Chapter6Policy
from indo_hcm.engine.trace import StepTrace


def group(id="NB", movements=("L", "T", "R"), width=7.0, phases=("P1",), g=30.0, **kw):
    return MovementGroupInput(id=id, movements=movements, width=width, phases=phases, effective_green=g, **kw)


def approach(id="NB", width=7.0, groups=None, phf=0.9, volumes=None, **kw):
    groups = groups if groups is not None else (group(id=id, width=width),)
    vols = volumes if volumes is not None else {"T": 648.0}
    if "volumes_classified" in kw:
        vols = None
    if "volumes_pcu" in kw:
        vols = kw.pop("volumes_pcu")
    return ApproachInput(id=id, width=width, groups=groups, phf=phf, volumes_pcu=vols, **kw)


def intersection(approaches=None, phases=None, C=120.0, **kw):
    phases = phases if phases is not None else (Phase("P1", 33.0, 3.0, 0.0), Phase("P2", 81.0, 3.0, 0.0))
    approaches = approaches if approaches is not None else (approach(),)
    return SignalizedInput(name="Test", cycle_length=C, phases=phases, approaches=approaches, **kw)


def two_approach(**kw):
    """NB on P1 (g 30) and EB on P2 (g 78); phases sum to C = 120."""
    eb = approach(id="EB", groups=(group(id="EB", phases=("P2",), g=78.0),), volumes={"T": 1800.0})
    return intersection(approaches=(approach(), eb), **kw)


def replace_group(inp, approach_idx=0, group_idx=0, **changes):
    a = inp.approaches[approach_idx]
    gs = list(a.groups)
    gs[group_idx] = dc.replace(gs[group_idx], **changes)
    aps = list(inp.approaches)
    aps[approach_idx] = dc.replace(a, groups=tuple(gs))
    return dc.replace(inp, approaches=tuple(aps))


def replace_approach(inp, approach_idx=0, **changes):
    aps = list(inp.approaches)
    aps[approach_idx] = dc.replace(aps[approach_idx], **changes)
    return dc.replace(inp, approaches=tuple(aps))


@pytest.fixture
def trace():
    return StepTrace()


@pytest.fixture
def policy():
    return Chapter6Policy()
