"""Layering rules: reference data and core depend only on the standard library."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "indo_hcm"
FORBIDDEN = {"streamlit", "sqlite3", "reportlab", "openpyxl", "plotly", "pandas", "numpy"}


def _imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module.split(".")[0])
    return names


FILES = sorted((SRC / "refdata").glob("*.py")) + sorted((SRC / "core").glob("*.py"))


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_refdata_and_core_use_no_ui_storage_or_report_libraries(path):
    assert not (_imports(path) & FORBIDDEN)


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.name)
def test_core_does_not_import_refdata(path):
    if path.parent.name == "core":
        tree = ast.parse(path.read_text(encoding="utf-8"))
        mods = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module]
        assert not any(m.startswith("indo_hcm.refdata") for m in mods)
