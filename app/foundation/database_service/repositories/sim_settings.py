"""``sim_settings``: the open simulation's own values for the settings in ``app/defaults.py``.

The module registers itself as the reader behind ``defaults.NAME``, so every use of a default
returns the simulation's value when it set one. Values are cached per open world file and the
cache is cleared on every write.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from app import defaults
from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.functions import world_db

__all__ = ["all_values", "clear", "read", "set_values"]

_cache: dict[str, Any] = {"path": None, "values": None}


def _current_path() -> Path | None:
    try:
        return world_db.path()
    except DatabaseNotConfigured:
        return None


def all_values() -> dict[str, Any]:
    """Every value this simulation has set (not the factory values)."""
    path = _current_path()
    if path is None:
        return {}
    if _cache["path"] == path and _cache["values"] is not None:
        return dict(_cache["values"])
    try:
        with world_db.connect() as conn:
            rows = conn.execute("SELECT key, value FROM sim_settings").fetchall()
    except sqlite3.OperationalError:  # a world file not yet migrated: no own settings
        rows = []
    values = {row["key"]: json.loads(row["value"]) for row in rows}
    _cache.update(path=path, values=values)
    return dict(values)


def read(name: str) -> Any:
    return all_values().get(name)


def set_values(values: dict[str, Any]) -> None:
    unknown = set(values) - set(defaults.FACTORY)
    if unknown:
        raise KeyError(f"no such settings: {', '.join(sorted(unknown))}")
    with world_db.write() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT INTO sim_settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, json.dumps(value)),
            )
    _cache.update(path=None, values=None)


def clear(keys: list[str] | None = None) -> None:
    """Back to factory values: for ``keys``, or for every setting."""
    with world_db.write() as conn:
        if keys is None:
            conn.execute("DELETE FROM sim_settings")
        else:
            conn.executemany("DELETE FROM sim_settings WHERE key = ?", [(k,) for k in keys])
    _cache.update(path=None, values=None)


defaults.set_reader(read)
