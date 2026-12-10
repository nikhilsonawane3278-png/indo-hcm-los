"""Shared fixtures: every service, storage and app test uses its own temporary SQLite file."""

from __future__ import annotations

import pytest


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / "test.db")
    monkeypatch.setenv("INDO_HCM_DB", path)
    return path
