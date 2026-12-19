"""Read another simulation's world without opening it: its file is opened read-only, so it can
neither change nor get in the way of the world that is being played."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.foundation.database_service.repositories.rows import loads

__all__ = ["actions", "events", "hour_minutes", "hours", "laws"]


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


def laws(world: Path) -> int:
    with _read(world) as conn:
        return conn.execute("SELECT COUNT(*) FROM laws WHERE active = 1").fetchone()[0]


def actions(folder: Path) -> tuple[int, int]:
    """Every action the villagers of a save tried, and how many were refused."""
    tried = refused = 0
    for path in folder.glob("agents/*/agent.db"):
        with _read(path) as conn:
            row = conn.execute("SELECT COUNT(*), COALESCE(SUM(refused), 0) FROM tool_calls")
            found = row.fetchone()
        tried, refused = tried + found[0], refused + found[1]
    return tried, refused


def hour_minutes(world: Path, count: int = 48) -> list[float]:
    """The real minutes of an hour, between each two of the last ``count`` hours in which something
    happened (a quiet hour logs nothing). Pauses show as long hours."""
    with _read(world) as conn:
        rows = conn.execute("SELECT round, MIN(at_ms) AS at FROM events GROUP BY round "
                            "ORDER BY round DESC LIMIT ?", (count + 1,)).fetchall()  # fmt: skip
    marks = [(r["round"], r["at"]) for r in rows][::-1]
    return [(b[1] - a[1]) / 60000 / (b[0] - a[0]) for a, b in zip(marks, marks[1:], strict=False)]
