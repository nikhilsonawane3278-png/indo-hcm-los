"""Engine rules from the approved checklist and the Step B conditions.

1. The engine imports no Streamlit, SQLite, ReportLab, OpenPyXL or Plotly (nor pandas/numpy).
2. Calculation modules contain no manual values: the only numeric literals allowed are 0, 1 and 2
   (identities, (X - 1), squares) and 100 (percent conversion). Every Indo-HCM value comes
   from the reference-data registry.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "indo_hcm"
ENGINE = SRC / "engine"
FORBIDDEN = {"streamlit", "sqlite3", "reportlab", "openpyxl", "plotly", "pandas", "numpy"}
ALLOWED_LITERALS = {0, 1, 2, 100}
CALC_MODULES = [
    ENGINE / "common" / "flow.py",
    ENGINE / "common" / "lookup.py",
    ENGINE / "common" / "settings.py",
    ENGINE / "common" / "result.py",
    ENGINE / "facilities" / "signalized" / "calculate.py",
    ENGINE / "facilities" / "signalized" / "delay.py",
    ENGINE / "facilities" / "signalized" / "movement_groups.py",
]
# Chapters built after Chapter 8 follow the same rule for their calculation and input modules.
LATER_CHAPTER_DIRS = ("multilane", "expressway", "urban", "two_lane", "roundabout", "pedestrian", "reliability")
CALC_MODULES += [p for d in LATER_CHAPTER_DIRS for p in sorted((ENGINE / "facilities" / d).glob("*.py"))
                 if p.name not in ("__init__.py", "outputs.py", "policy.py")]
ENGINE_FILES = sorted(ENGINE.rglob("*.py"))


def _imports(tree: ast.AST) -> set[str]:
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
    return names


@pytest.mark.parametrize("path", ENGINE_FILES, ids=lambda p: str(p.relative_to(ENGINE)))
def test_engine_has_no_ui_storage_or_report_imports(path):
    mods = _imports(ast.parse(path.read_text(encoding="utf-8")))
    assert not {m.split(".")[0] for m in mods} & FORBIDDEN
    assert not any(m.startswith(("indo_hcm.app", "indo_hcm.storage", "indo_hcm.reports", "indo_hcm.services"))
                   for m in mods)


@pytest.mark.parametrize("path", CALC_MODULES, ids=lambda p: p.name)
def test_no_hardcoded_manual_values(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
                and not isinstance(node.value, bool) and node.value not in ALLOWED_LITERALS:
            found.append((node.lineno, node.value))
    assert not found, f"numeric literals in {path.name}: {found}"


def test_calc_modules_list_is_complete():
    on_disk = {p for p in ENGINE_FILES if p.parent.name in ("common", "signalized")
               and p.name not in ("__init__.py", "inputs.py", "outputs.py")}
    on_disk |= {p for p in ENGINE_FILES if p.parent.name in LATER_CHAPTER_DIRS
                and p.name not in ("__init__.py", "outputs.py", "policy.py")}
    assert on_disk == set(CALC_MODULES)
