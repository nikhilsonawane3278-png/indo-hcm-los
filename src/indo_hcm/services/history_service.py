"""Saved Chapter 6 analyses: list, open (inputs and settings back into the form), delete.
Minimal for Step E; the History page (filters, compare, duplicate) comes later."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Any

from indo_hcm.services.settings_service import FACILITY
from indo_hcm.storage import repository
from indo_hcm.storage.db import connection


def list_saved(limit: int = 50, db_path: str | None = None) -> list[dict[str, Any]]:
    with connection(db_path) as conn:
        return repository.list_analyses(conn, facility=FACILITY, limit=limit)


def open_saved(analysis_id: int, db_path: str | None = None) -> dict[str, Any] | None:
    """The saved record as plain data: form inputs, settings, outputs, warnings, step count, versions."""
    with connection(db_path) as conn:
        rec = repository.get_analysis(conn, analysis_id)
    if rec is None:
        return None
    return {"id": rec.id, "title": rec.title, "form": rec.inputs, "policy": rec.policy, "outputs": rec.outputs,
            "los": rec.los, "primary_value": rec.primary_value, "status": rec.status,
            "warnings": [w.__dict__ for w in rec.warnings], "step_count": len(rec.steps),
            "steps": [json.loads(json.dumps(asdict(s))) for s in rec.steps],
            "engine_version": rec.engine_version, "data_version": rec.data_version, "created_at": rec.created_at}


def delete_saved(analysis_id: int, db_path: str | None = None) -> bool:
    with connection(db_path) as conn:
        return repository.delete_analysis(conn, analysis_id)
