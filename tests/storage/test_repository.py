"""Step E: SQLite schema, migrations and repository (temporary databases only)."""

from __future__ import annotations

import sqlite3
from dataclasses import replace

import pytest

from indo_hcm.storage import db, repository
from indo_hcm.storage.repository import AnalysisRecord, StepRow, WarningRow

ARCHITECTURE_TABLES = {"schema_version", "projects", "policies", "analyses", "calculation_steps",
                       "analysis_warnings", "field_datasets", "analysis_datasets", "report_exports"}


@pytest.fixture
def conn(db_path):
    c = db.open_db(db_path)
    yield c
    c.close()


def record(**kw) -> AnalysisRecord:
    base = AnalysisRecord(
        facility="signalized", sub_type="ch6", title="Test", inputs={"name": "Test", "cycle_length": 120.0},
        outputs={"intersection": {"delay": 40.5, "los": "C"}}, los="C", primary_measure="dI",
        primary_value=40.5, policy={"volume_basis": "eq_6_1"}, engine_version="0.1.0", data_version="v",
        status="warning",
        steps=(StepRow(1, "B4", "Peak flow", "group A", "Eq 6.1", "v = V/PHF",
                       [{"name": "V", "value": 648.0, "unit": "PCU/h", "origin": "user input"}], "648/0.9 = 720",
                       720.0, "PCU/h", "Indo-HCM 2017, Ch. 6, Eq 6.1, p. 6-7", ("Eq 6.1",),
                       [["S1", "volume_basis=eq_6_1"]], "note", ("E6-01",), False),
               StepRow(2, "B23", "Intersection LOS", "intersection", "Table 6.7", "", [], "40.5 -> C", "C", "",
                       "Table 6.7", (), [], "", (), True)),
        warnings=(WarningRow("warning", "L_blank", "Lost time L not given."),
                  WarningRow("info", "interpretation:S6", "worse", erratum_ids=("E6-11", "E6-12"))))
    return replace(base, **kw)


def tables(conn):
    return {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def test_all_architecture_tables_exist(conn):
    assert ARCHITECTURE_TABLES <= tables(conn)


def test_migration_recorded_once_and_rerun_is_a_no_op(conn):
    assert [r[0] for r in conn.execute("SELECT version FROM schema_version")] == [1]
    assert db.migrate(conn) == []
    assert conn.execute("SELECT COUNT(*) FROM schema_version").fetchone()[0] == 1


def test_reopening_an_existing_file_keeps_data(db_path, conn):
    aid = repository.save_analysis(conn, record())
    with db.connection(db_path) as again:
        assert repository.get_analysis(again, aid).title == "Test"


def test_foreign_keys_on_and_wal_for_files(conn):
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_in_memory_database_works():
    c = db.open_db(":memory:")
    assert ARCHITECTURE_TABLES <= tables(c)
    c.close()


def test_default_path_follows_environment(db_path):
    assert db.default_path() == db_path


def test_default_path_without_environment(monkeypatch):
    monkeypatch.delenv("INDO_HCM_DB", raising=False)
    assert db.default_path().replace("\\", "/") == "data/indo_hcm.db"


def test_save_and_load_round_trip(conn):
    rec = record()
    aid = repository.save_analysis(conn, rec)
    got = repository.get_analysis(conn, aid)
    assert got.id == aid and got.created_at
    for f in ("facility", "sub_type", "title", "inputs", "outputs", "los", "primary_measure", "primary_value",
              "policy", "engine_version", "data_version", "status", "steps", "warnings"):
        assert getattr(got, f) == getattr(rec, f), f


def test_get_missing_analysis_is_none(conn):
    assert repository.get_analysis(conn, 999) is None


def test_list_newest_first_and_filters(conn):
    a = repository.save_analysis(conn, record(title="first"))
    b = repository.save_analysis(conn, record(title="second", facility="other"))
    assert [r["id"] for r in repository.list_analyses(conn)] == [b, a]
    assert [r["title"] for r in repository.list_analyses(conn, facility="signalized")] == ["first"]
    assert len(repository.list_analyses(conn, limit=1)) == 1


def test_delete_cascades_to_steps_and_warnings(conn):
    aid = repository.save_analysis(conn, record())
    assert repository.delete_analysis(conn, aid)
    for t in ("calculation_steps", "analysis_warnings"):
        assert conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] == 0
    assert not repository.delete_analysis(conn, aid)


def test_bad_status_is_rejected(conn):
    with pytest.raises(ValueError):
        repository.save_analysis(conn, record(status="maybe"))


def test_save_is_one_transaction(conn):
    """A failing warning row leaves no analysis and no steps behind."""
    bad = record(warnings=(WarningRow("fatal", "x", "y"),))
    with pytest.raises(ValueError):
        repository.save_analysis(conn, bad)
    assert conn.execute("SELECT COUNT(*) FROM analyses").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM calculation_steps").fetchone()[0] == 0


def test_database_constraints_reject_bad_rows(conn):
    with pytest.raises(sqlite3.IntegrityError):
        with conn:
            conn.execute("INSERT INTO calculation_steps (analysis_id, seq, step_id, title, scope, equation_id, "
                         "equation_latex, inputs_json, substituted, result_json, result_unit, source_ref, "
                         "refdata_ids, settings_json, note, erratum_ids, is_final) "
                         "VALUES (12345, 1, 'B1', '', '', '', '', '[]', '', 'null', '', '', '', '[]', '', '', 0)")


def test_projects(conn):
    pid = repository.create_project(conn, "Corridor study", location="Hyderabad")
    assert repository.list_projects(conn)[0]["name"] == "Corridor study"
    aid = repository.save_analysis(conn, record(project_id=pid))
    assert repository.list_analyses(conn, project_id=pid)[0]["id"] == aid
    with pytest.raises(ValueError):
        repository.create_project(conn, "  ")


def test_named_policies_upsert_and_single_default(conn):
    a = repository.save_policy(conn, "signalized", "Approved", {"volume_basis": "eq_6_1"}, is_default=True)
    b = repository.save_policy(conn, "signalized", "Example", {"volume_basis": "example_convention"},
                               is_default=True)
    again = repository.save_policy(conn, "signalized", "Approved", {"volume_basis": "eq_6_1", "x": "y"})
    assert again == a and a != b
    rows = {r["name"]: r for r in repository.list_policies(conn, "signalized")}
    assert rows["Approved"]["policy"] == {"volume_basis": "eq_6_1", "x": "y"}
    assert [r["name"] for r in rows.values() if r["is_default"]] == ["Example"]
    assert repository.get_policy(conn, b)["policy"]["volume_basis"] == "example_convention"
    assert repository.get_policy(conn, 999) is None
    with pytest.raises(ValueError):
        repository.save_policy(conn, "signalized", "", {})
