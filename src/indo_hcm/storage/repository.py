"""Save and load analyses, steps, warnings, projects and named policies.

Works on plain records only: it knows nothing about the engine. The services layer
turns engine results into these records (Architecture doc, Sections 4.5 and 7).
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from indo_hcm.storage.db import now

LEVELS = ("info", "warning", "error")
STATUSES = ("ok", "warning", "error")


@dataclass(frozen=True)
class StepRow:
    seq: int
    step_id: str
    title: str
    scope: str
    equation_id: str
    equation_latex: str
    inputs: list[dict[str, Any]]
    substituted: str
    result: Any
    result_unit: str
    source_ref: str
    refdata_ids: tuple[str, ...] = ()
    settings: dict[str, str] = field(default_factory=dict)
    note: str = ""
    erratum_ids: tuple[str, ...] = ()
    is_final: bool = False


@dataclass(frozen=True)
class WarningRow:
    level: str
    code: str
    message: str
    scope: str = ""
    field: str = ""
    source_ref: str = ""
    erratum_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class AnalysisRecord:
    facility: str
    sub_type: str
    title: str
    inputs: dict[str, Any]
    outputs: dict[str, Any]
    los: str | None
    primary_measure: str | None
    primary_value: float | None
    policy: dict[str, str]
    engine_version: str
    data_version: str
    status: str
    steps: tuple[StepRow, ...] = ()
    warnings: tuple[WarningRow, ...] = ()
    project_id: int | None = None
    policy_id: int | None = None
    parent_id: int | None = None
    id: int | None = None
    created_at: str | None = None


def _dumps(x: Any) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def _join(ids) -> str:
    return ",".join(ids)


def _split(text: str) -> tuple[str, ...]:
    return tuple(t for t in text.split(",") if t)


# --- projects -------------------------------------------------------------------------------

def create_project(conn: sqlite3.Connection, name: str, location: str = "", client: str = "",
                   notes: str = "") -> int:
    if not name.strip():
        raise ValueError("Project name is required.")
    with conn:
        cur = conn.execute("INSERT INTO projects (name, location, client, notes, created_at) VALUES (?,?,?,?,?)",
                           (name.strip(), location, client, notes, now()))
    return cur.lastrowid


def list_projects(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute("SELECT * FROM projects ORDER BY name")]


# --- named policies -------------------------------------------------------------------------

def save_policy(conn: sqlite3.Connection, facility: str, name: str, policy: dict[str, str],
                is_default: bool = False) -> int:
    if not name.strip():
        raise ValueError("Policy name is required.")
    with conn:
        if is_default:
            conn.execute("UPDATE policies SET is_default = 0 WHERE facility = ?", (facility,))
        conn.execute(
            "INSERT INTO policies (facility, name, policy_json, is_default, created_at) VALUES (?,?,?,?,?) "
            "ON CONFLICT (facility, name) DO UPDATE SET policy_json = excluded.policy_json, "
            "is_default = excluded.is_default",
            (facility, name.strip(), _dumps(policy), int(is_default), now()))
        row = conn.execute("SELECT id FROM policies WHERE facility = ? AND name = ?",
                           (facility, name.strip())).fetchone()
    return row["id"]


def list_policies(conn: sqlite3.Connection, facility: str) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM policies WHERE facility = ? ORDER BY name", (facility,))
    return [{**dict(r), "policy": json.loads(r["policy_json"])} for r in rows]


def get_policy(conn: sqlite3.Connection, policy_id: int) -> dict[str, Any] | None:
    r = conn.execute("SELECT * FROM policies WHERE id = ?", (policy_id,)).fetchone()
    return None if r is None else {**dict(r), "policy": json.loads(r["policy_json"])}


# --- analyses -------------------------------------------------------------------------------

def save_analysis(conn: sqlite3.Connection, rec: AnalysisRecord) -> int:
    """Insert an analysis with its steps and warnings in one transaction."""
    if rec.status not in STATUSES:
        raise ValueError(f"status must be one of {STATUSES}")
    with conn:
        cur = conn.execute(
            "INSERT INTO analyses (project_id, facility, sub_type, title, inputs_json, outputs_json, los, "
            "primary_measure, primary_value, policy_id, policy_json, engine_version, data_version, status, "
            "created_at, parent_id) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (rec.project_id, rec.facility, rec.sub_type, rec.title, _dumps(rec.inputs), _dumps(rec.outputs),
             rec.los, rec.primary_measure, rec.primary_value, rec.policy_id, _dumps(rec.policy),
             rec.engine_version, rec.data_version, rec.status, now(), rec.parent_id))
        aid = cur.lastrowid
        conn.executemany(
            "INSERT INTO calculation_steps (analysis_id, seq, step_id, title, scope, equation_id, equation_latex, "
            "inputs_json, substituted, result_json, result_unit, source_ref, refdata_ids, settings_json, note, "
            "erratum_ids, is_final) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(aid, s.seq, s.step_id, s.title, s.scope, s.equation_id, s.equation_latex, _dumps(s.inputs),
              s.substituted, _dumps(s.result), s.result_unit, s.source_ref, _join(s.refdata_ids),
              _dumps(s.settings), s.note, _join(s.erratum_ids), int(s.is_final)) for s in rec.steps])
        for w in rec.warnings:
            if w.level not in LEVELS:
                raise ValueError(f"warning level must be one of {LEVELS}")
        conn.executemany(
            "INSERT INTO analysis_warnings (analysis_id, level, code, message, scope, field, source_ref, "
            "erratum_ids) VALUES (?,?,?,?,?,?,?,?)",
            [(aid, w.level, w.code, w.message, w.scope, w.field, w.source_ref, _join(w.erratum_ids))
             for w in rec.warnings])
    return aid


def list_analyses(conn: sqlite3.Connection, facility: str | None = None, project_id: int | None = None,
                  limit: int = 50) -> list[dict[str, Any]]:
    sql = ("SELECT id, project_id, facility, sub_type, title, los, primary_measure, primary_value, status, "
           "created_at, parent_id FROM analyses")
    where, args = [], []
    if facility:
        where.append("facility = ?")
        args.append(facility)
    if project_id is not None:
        where.append("project_id = ?")
        args.append(project_id)
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(limit)
    return [dict(r) for r in conn.execute(sql, args)]


def get_analysis(conn: sqlite3.Connection, analysis_id: int) -> AnalysisRecord | None:
    r = conn.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
    if r is None:
        return None
    steps = tuple(
        StepRow(seq=s["seq"], step_id=s["step_id"], title=s["title"], scope=s["scope"],
                equation_id=s["equation_id"], equation_latex=s["equation_latex"],
                inputs=json.loads(s["inputs_json"]), substituted=s["substituted"],
                result=json.loads(s["result_json"]), result_unit=s["result_unit"], source_ref=s["source_ref"],
                refdata_ids=_split(s["refdata_ids"]), settings=json.loads(s["settings_json"]), note=s["note"],
                erratum_ids=_split(s["erratum_ids"]), is_final=bool(s["is_final"]))
        for s in conn.execute("SELECT * FROM calculation_steps WHERE analysis_id = ? ORDER BY seq", (analysis_id,)))
    warnings = tuple(
        WarningRow(level=w["level"], code=w["code"], message=w["message"], scope=w["scope"], field=w["field"],
                   source_ref=w["source_ref"], erratum_ids=_split(w["erratum_ids"]))
        for w in conn.execute("SELECT * FROM analysis_warnings WHERE analysis_id = ? ORDER BY id", (analysis_id,)))
    return AnalysisRecord(
        facility=r["facility"], sub_type=r["sub_type"], title=r["title"], inputs=json.loads(r["inputs_json"]),
        outputs=json.loads(r["outputs_json"]), los=r["los"], primary_measure=r["primary_measure"],
        primary_value=r["primary_value"], policy=json.loads(r["policy_json"]), engine_version=r["engine_version"],
        data_version=r["data_version"], status=r["status"], steps=steps, warnings=warnings,
        project_id=r["project_id"], policy_id=r["policy_id"], parent_id=r["parent_id"], id=r["id"],
        created_at=r["created_at"])


def delete_analysis(conn: sqlite3.Connection, analysis_id: int) -> bool:
    with conn:
        cur = conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
    return cur.rowcount == 1


# --- report exports -------------------------------------------------------------------------

FORMATS = ("pdf", "xlsx")


def log_export(conn: sqlite3.Connection, analysis_id: int, fmt: str, file_path: str) -> int:
    if fmt not in FORMATS:
        raise ValueError(f"format must be one of {FORMATS}")
    with conn:
        cur = conn.execute("INSERT INTO report_exports (analysis_id, format, file_path, created_at) VALUES (?,?,?,?)",
                           (analysis_id, fmt, file_path, now()))
    return cur.lastrowid


def list_exports(conn: sqlite3.Connection, analysis_id: int) -> list[dict[str, Any]]:
    return [dict(r) for r in conn.execute("SELECT * FROM report_exports WHERE analysis_id = ? ORDER BY id",
                                          (analysis_id,))]


def get_project(conn: sqlite3.Connection, project_id: int) -> dict[str, Any] | None:
    r = conn.execute("SELECT * FROM projects WHERE id = ?", (project_id,)).fetchone()
    return None if r is None else dict(r)
