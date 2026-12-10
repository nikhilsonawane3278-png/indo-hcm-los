"""Chapter 6 and Chapter 8 are kept apart (approved Chapter 8 checklist, Section 2).

* The Chapter 8 data, errata and registry modules import nothing from the Chapter 6
  modules, and the Chapter 6 modules import nothing from Chapter 8.
* Neither chapter's registry can return the other's items.
* No Chapter 6 source file mentions a Chapter 8 id, and vice versa.
* Shared modules (core.sources, refdata.schema, refdata.errata_base) hold no chapter values.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

from indo_hcm.refdata import ch08_registry, registry

SRC = Path(__file__).resolve().parents[2] / "src" / "indo_hcm"
REFDATA = SRC / "refdata"
CH6_MODULES = {"indo_hcm.refdata.ch06_signalized", "indo_hcm.refdata.errata", "indo_hcm.refdata.registry"}
CH8_MODULES = {"indo_hcm.refdata.ch08_unsignalized", "indo_hcm.refdata.ch08_errata", "indo_hcm.refdata.ch08_registry"}
CH6_FILES = [REFDATA / "ch06_signalized.py", REFDATA / "errata.py", REFDATA / "registry.py",
             *sorted((SRC / "engine" / "facilities" / "signalized").glob("*.py"))]
CH8_FILES = [REFDATA / "ch08_unsignalized.py", REFDATA / "ch08_errata.py", REFDATA / "ch08_registry.py",
             *sorted((SRC / "engine" / "facilities").glob("unsignalized/*.py"))]
SHARED = [SRC / "core" / "sources.py", REFDATA / "schema.py", REFDATA / "errata_base.py"]


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module)
            mods.update(f"{node.module}.{a.name}" for a in node.names)
    return mods


@pytest.mark.parametrize("path", CH8_FILES, ids=lambda p: p.name)
def test_chapter_8_imports_no_chapter_6_module(path):
    mods = _imported_modules(path)
    assert not mods & CH6_MODULES
    assert not any("signalized" in m and "unsignalized" not in m for m in mods)


@pytest.mark.parametrize("path", CH6_FILES, ids=lambda p: p.name)
def test_chapter_6_imports_no_chapter_8_module(path):
    mods = _imported_modules(path)
    assert not mods & CH8_MODULES
    assert not any("unsignalized" in m or "ch08" in m for m in mods)


@pytest.mark.parametrize("path", CH6_FILES, ids=lambda p: p.name)
def test_chapter_6_code_names_no_chapter_8_ids(path):
    assert not re.search(r"\b(R8-\d|E8-\d|Eq 8\.|S8-\d)", path.read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", CH8_FILES, ids=lambda p: p.name)
def test_chapter_8_code_names_no_chapter_6_ids(path):
    assert not re.search(r"\b(R6-\d|E6-\d|Eq 6\.|ch6\()", path.read_text(encoding="utf-8"))


def test_registries_are_disjoint():
    assert set(registry.all_items()).isdisjoint(ch08_registry.all_items())
    assert set(registry.ERRATA).isdisjoint(ch08_registry.ERRATA)
    assert all(i.source.chapter == 6 for i in registry.all_items().values())
    assert all(i.source.chapter == 8 for i in ch08_registry.all_items().values())


@pytest.mark.parametrize("path", SHARED, ids=lambda p: p.name)
def test_shared_modules_hold_no_chapter_values(path):
    mods = _imported_modules(path)
    assert not mods & (CH6_MODULES | CH8_MODULES)
    assert not re.search(r"\b(R[68]-\d|E[68]-\d)", path.read_text(encoding="utf-8"))


CH8_UPPER_FILES = [SRC / "services" / "unsignalized.py", SRC / "services" / "report_ch08.py",
                   SRC / "services" / "examples_ch08.py", SRC / "reports" / "model_ch08.py",
                   SRC / "app" / "pages" / "08_Unsignalized_Intersections.py"]


@pytest.mark.parametrize("path", CH8_UPPER_FILES, ids=lambda p: p.name)
def test_chapter_8_services_reports_and_page_use_no_chapter_6_data_or_engine(path):
    """Step E-G: the Chapter 8 service, report and page code reads Chapter 8 data and engine only
    (shared helpers such as Outcome or the report writers are facility-neutral)."""
    mods = _imported_modules(path)
    assert not mods & CH6_MODULES
    assert not any(m.startswith("indo_hcm.engine.facilities.signalized") or m.startswith("indo_hcm.engine.policy")
                   or m.endswith("trace_service") or m.endswith("settings_service") for m in mods)


# Chapters built after Chapter 8: each chapter's data, errata, registry and engine read only that chapter.
LATER = {3: ("ch03_multilane", "ch03_errata", "ch03_registry", "multilane"),
         4: ("ch04_expressways", "ch04_errata", "ch04_registry", "expressway"),
         5: ("ch05_urban_roads", "ch05_errata", "ch05_registry", "urban"),
         2: ("ch02_two_lane", "ch02_errata", "ch02_registry", "two_lane"),
         7: ("ch07_roundabouts", "ch07_errata", "ch07_registry", "roundabout"),
         9: ("ch09_pedestrian", "ch09_errata", "ch09_registry", "pedestrian"),
         10: ("ch10_reliability", "ch10_errata", "ch10_registry", "reliability")}
_REFDATA_ALL = {f"indo_hcm.refdata.{m}" for mods in LATER.values() for m in mods[:3]} | CH6_MODULES | CH8_MODULES
_ENGINES_ALL = {"signalized", "unsignalized", *(mods[3] for mods in LATER.values())}


def _later_files():
    for ch, (data, errata, reg_, engine) in LATER.items():
        files = [REFDATA / f"{data}.py", REFDATA / f"{errata}.py", REFDATA / f"{reg_}.py",
                 *sorted((SRC / "engine" / "facilities" / engine).glob("*.py"))]
        for f in files:
            yield ch, f


@pytest.mark.parametrize("ch,path", list(_later_files()), ids=lambda x: getattr(x, "name", str(x)))
def test_later_chapters_read_only_their_own_data(ch, path):
    data, errata, reg_, engine = LATER[ch]
    own = {f"indo_hcm.refdata.{m}" for m in (data, errata, reg_)}
    mods = _imported_modules(path)
    assert not (mods & _REFDATA_ALL) - own
    for other in _ENGINES_ALL - {engine}:
        assert not any(m.startswith(f"indo_hcm.engine.facilities.{other}") for m in mods)
