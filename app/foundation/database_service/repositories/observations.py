"""The agent's ``observations``: what it saw, heard, received or read (current agent)."""

from __future__ import annotations

from app.foundation.database_service.functions import agent_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = ["add", "event_ids", "mark_seen", "recent", "unseen"]


def add(
    round_no: int,
    kind: str,
    text: str,
    *,
    event_id: int | None = None,
    place: str | None = None,
    source: str | None = None,
) -> int:
    with agent_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO observations (round, event_id, kind, place, source, text) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (round_no, event_id, kind, place, source, text),
        )
    return int(cursor.lastrowid)


def event_ids(after: int, since_round: int) -> list[int]:
    """The events after ``after`` that this agent saw or heard, from hour ``since_round`` on."""
    with agent_db.connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT event_id FROM observations WHERE round >= ? AND event_id > ?",
            (since_round, after),
        ).fetchall()
    return [row["event_id"] for row in rows]


def unseen(limit: int = 60) -> list[dict]:
    with agent_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM observations WHERE seen = 0 ORDER BY id LIMIT ?", (limit,)
        ).fetchall()
    return as_dicts(rows)


def recent(limit: int = 40, since_round: int | None = None) -> list[dict]:
    sql, args = "SELECT * FROM observations", []
    if since_round is not None:
        sql, args = sql + " WHERE round >= ?", [since_round]
    with agent_db.connect() as conn:
        rows = conn.execute(f"{sql} ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()
    return list(reversed(as_dicts(rows)))


def mark_seen(up_to_id: int) -> None:
    with agent_db.write() as conn:
        conn.execute("UPDATE observations SET seen = 1 WHERE id <= ? AND seen = 0", (up_to_id,))
