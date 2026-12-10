"""Database connection and migrations: foreign keys on, WAL for file databases."""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

MIGRATIONS = Path(__file__).resolve().parent / "migrations"
ENV_VAR = "INDO_HCM_DB"
DEFAULT_PATH = Path("data") / "indo_hcm.db"


def default_path() -> str:
    """Database file: $INDO_HCM_DB if set, else data/indo_hcm.db under the working directory."""
    return os.environ.get(ENV_VAR) or str(DEFAULT_PATH)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def migration_files() -> list[tuple[int, Path]]:
    out = []
    for p in sorted(MIGRATIONS.glob("*.sql")):
        out.append((int(p.name.split("_", 1)[0]), p))
    return out


def migrate(conn: sqlite3.Connection) -> list[int]:
    """Apply every migration not yet recorded in schema_version. Returns the versions applied."""
    has_table = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_version'").fetchone()
    done = {r[0] for r in conn.execute("SELECT version FROM schema_version")} if has_table else set()
    applied = []
    for version, path in migration_files():
        if version in done:
            continue
        with conn:
            conn.executescript("BEGIN;" + path.read_text(encoding="utf-8")
                               + f"\nINSERT INTO schema_version (version, applied_at) VALUES ({version}, '{now()}');"
                               + "COMMIT;")
        applied.append(version)
    return applied


def open_db(path: str | None = None) -> sqlite3.Connection:
    """Open (and create or migrate) the database. ':memory:' gives a private in-memory database."""
    path = path or default_path()
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if path != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL")
    migrate(conn)
    return conn


@contextmanager
def connection(path: str | None = None) -> Iterator[sqlite3.Connection]:
    conn = open_db(path)
    try:
        yield conn
    finally:
        conn.close()
