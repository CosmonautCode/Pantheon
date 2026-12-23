"""Read another simulation's world without opening it: its file is opened read-only, so it can
neither change nor get in the way of the world that is being played."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.foundation.database_service.repositories.rows import loads

__all__ = ["events", "hours"]


@contextmanager
def _read(world: Path) -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(f"{world.resolve().as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


def hours(world: Path) -> list[dict[str, Any]]:
    """The figures kept for each hour, oldest first."""
    with _read(world) as conn:
        rows = conn.execute("SELECT round, data FROM metric_snapshots ORDER BY round").fetchall()
    return [{"round": r["round"], **loads(r["data"], {})} for r in rows]


def events(world: Path, since: int, kinds: frozenset[str], limit: int) -> list[dict[str, Any]]:
    """The first ``limit`` events of ``kinds`` from hour ``since`` on."""
    marks = ", ".join("?" * len(kinds))
    with _read(world) as conn:
        rows = conn.execute(
            f"SELECT round, kind, text FROM events WHERE round >= ? AND kind IN ({marks}) "
            "ORDER BY id LIMIT ?", (since, *sorted(kinds), limit)).fetchall()  # fmt: skip
    return [dict(r) for r in rows]
