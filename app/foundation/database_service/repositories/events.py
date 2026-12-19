"""The ``events`` table: the log of truth. One row per resolved effect."""

from __future__ import annotations

from typing import Any

from app.foundation.common_service.clock import now_ms
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts, dumps, loads

__all__ = [
    "add_data",
    "after",
    "append",
    "count_by_kind",
    "last_by",
    "get",
    "latest",
    "of_round",
    "record",
]


def append(
    round_no: int,
    kind: str,
    *,
    actor: str | None = None,
    target: str | None = None,
    place: str | None = None,
    public: bool = True,
    text: str | None = None,
    data: dict[str, Any] | None = None,
) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO events (round, at_ms, kind, actor, target, place, public, text, data) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (round_no, now_ms(), kind, actor, target, place, int(public), text, dumps(data or {})),
        )
    return int(cursor.lastrowid)


def record(run: TurnRun, kind: str, text: str, **fields: Any) -> int:
    """An event done by the acting agent at its place, remembered on the turn."""
    fields.setdefault("place", run.place)
    event_id = append(run.round, kind, actor=run.slug, text=text, **fields)
    run.events.append(event_id)
    return event_id


def _decode(rows: list[dict]) -> list[dict]:
    for row in rows:
        row["data"] = loads(row["data"], {})
        row["public"] = bool(row["public"])
    return rows


def get(event_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM events WHERE id = ?", (event_id,)).fetchone()
    return _decode([dict(row)])[0] if row else None


def after(event_id: int, limit: int = 500) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM events WHERE id > ? ORDER BY id LIMIT ?", (event_id, limit)
        ).fetchall()
    return _decode(as_dicts(rows))


def latest(limit: int = 100, kind: str | None = None) -> list[dict]:
    """The newest events, oldest first."""
    sql, args = "SELECT * FROM events", []
    if kind:
        sql, args = sql + " WHERE kind = ?", [kind]
    with world_db.connect() as conn:
        rows = conn.execute(f"{sql} ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()
    return list(reversed(_decode(as_dicts(rows))))


def last_round_of(kinds: frozenset[str]) -> int | None:
    """The round of the newest event of any of ``kinds``."""
    marks = ", ".join("?" * len(kinds))
    with world_db.connect() as conn:
        row = conn.execute(f"SELECT MAX(round) AS last FROM events WHERE kind IN ({marks})",
                           sorted(kinds)).fetchone()  # fmt: skip
    return row["last"]


def since(round_no: int, kinds: frozenset[str]) -> list[dict]:
    """Events of ``kinds`` from hour ``round_no`` on, oldest first."""
    marks = ", ".join("?" * len(kinds))
    with world_db.connect() as conn:
        rows = conn.execute(f"SELECT * FROM events WHERE round >= ? AND kind IN ({marks}) "
                            "ORDER BY id", (round_no, *sorted(kinds))).fetchall()  # fmt: skip
    return _decode(as_dicts(rows))


def last_by(actor: str, kind: str) -> dict | None:
    """The newest event of ``kind`` by ``actor``, or None."""
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM events WHERE kind = ? AND actor = ? ORDER BY id DESC "
                           "LIMIT 1", (kind, actor)).fetchone()  # fmt: skip
    return _decode([dict(row)])[0] if row else None


def of_round(round_no: int) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT * FROM events WHERE round = ? ORDER BY id", (round_no,))
        return _decode(as_dicts(rows.fetchall()))


def count_by_kind() -> dict[str, int]:
    """Kept by a trigger on each insert, so the cost does not grow with the log."""
    with world_db.connect() as conn:
        rows = conn.execute("SELECT kind, n FROM event_counts").fetchall()
    return {row["kind"]: row["n"] for row in rows}


def add_data(event_id: int, **values: Any) -> None:
    """Add keys to an event's data (the tone of a line, measured after it was said)."""
    found = get(event_id)
    if found is None:
        return
    with world_db.write() as conn:
        conn.execute(
            "UPDATE events SET data = ? WHERE id = ?",
            (dumps({**found["data"], **values}), event_id),
        )
