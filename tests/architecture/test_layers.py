"""Step E layering: app -> services -> engine/storage. The app never imports the engine, refdata or storage,
and the engine and refdata never import Streamlit or SQLite."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src" / "indo_hcm"


def _modules(path: Path) -> set[str]:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(a.name for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            names.add(node.module)
    return names


def files(pkg):
    return sorted((SRC / pkg).rglob("*.py"))


@pytest.mark.parametrize("path", files("app"), ids=lambda p: str(p.relative_to(SRC)))
def test_app_calls_services_only(path):
    mods = _modules(path)
    assert not any(m.startswith(("indo_hcm.engine", "indo_hcm.refdata", "indo_hcm.storage")) for m in mods)
    assert "sqlite3" not in mods


@pytest.mark.parametrize("path", files("engine") + files("refdata") + files("core"),
                         ids=lambda p: str(p.relative_to(SRC)))
def test_engine_refdata_core_free_of_streamlit_and_sqlite(path):
    mods = {m.split(".")[0] for m in _modules(path)}
    assert not mods & {"streamlit", "sqlite3"}


@pytest.mark.parametrize("path", files("services") + files("storage"), ids=lambda p: str(p.relative_to(SRC)))
def test_services_and_storage_do_not_import_streamlit_or_app(path):
    mods = _modules(path)
    assert "streamlit" not in {m.split(".")[0] for m in mods}
    assert not any(m.startswith("indo_hcm.app") for m in mods)


@pytest.mark.parametrize("path", files("storage"), ids=lambda p: str(p.relative_to(SRC)))
def test_storage_knows_nothing_of_the_engine(path):
    assert not any(m.startswith(("indo_hcm.engine", "indo_hcm.refdata", "indo_hcm.services"))
                   for m in _modules(path))


def test_only_storage_writes_sql():
    for path in files("services") + files("app"):
        text = path.read_text(encoding="utf-8")
        assert "execute(" not in text, path


@pytest.mark.parametrize("path", files("reports"), ids=lambda p: str(p.relative_to(SRC)))
def test_reports_depend_on_no_other_layer(path):
    mods = _modules(path)
    assert not any(m.startswith(("indo_hcm.engine", "indo_hcm.refdata", "indo_hcm.storage", "indo_hcm.services",
                                 "indo_hcm.app")) for m in mods)
    assert not {m.split(".")[0] for m in mods} & {"streamlit", "sqlite3"}


@pytest.mark.parametrize("path", files("engine") + files("refdata") + files("core"),
                         ids=lambda p: str(p.relative_to(SRC)))
def test_engine_refdata_core_free_of_report_libraries(path):
    assert not {m.split(".")[0] for m in _modules(path)} & {"reportlab", "openpyxl", "plotly", "kaleido"}
