"""The agent's ``diary``, ``soul`` entries and ``todo`` list (current agent)."""

from __future__ import annotations

from app.foundation.database_service.functions import agent_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = [
    "add_diary",
    "add_soul",
    "add_todo",
    "diary",
    "finish_todo",
    "open_todos",
    "soul",
]


def add_diary(day: int, author: str, text: str, round_no: int) -> int:
    with agent_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO diary (day, author, text, round) VALUES (?, ?, ?, ?)",
            (day, author, text, round_no),
        )
    return int(cursor.lastrowid)


def diary(limit: int = 10) -> list[dict]:
    with agent_db.connect() as conn:
        rows = conn.execute("SELECT * FROM diary ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return list(reversed(as_dicts(rows)))


def add_soul(text: str, status: str = "approved", round_no: int = 0) -> int:
    with agent_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO soul (text, status, round) VALUES (?, ?, ?)", (text, status, round_no)
        )
    return int(cursor.lastrowid)


def soul(status: str | None = "approved") -> list[dict]:
    sql, args = "SELECT * FROM soul", ()
    if status:
        sql, args = sql + " WHERE status = ?", (status,)
    with agent_db.connect() as conn:
        return as_dicts(conn.execute(f"{sql} ORDER BY id", args).fetchall())


def add_todo(text: str, round_no: int, kind: str = "own", ref: str | None = None) -> int:
    with agent_db.write() as conn:
        if kind == "intention":  # one current intention: the newest replaces the old
            conn.execute("UPDATE todo SET done = 1 WHERE kind = 'intention' AND done = 0")
        cursor = conn.execute(
            "INSERT INTO todo (text, kind, ref, round) VALUES (?, ?, ?, ?)",
            (text, kind, ref, round_no),
        )
    return int(cursor.lastrowid)


def open_todos() -> list[dict]:
    with agent_db.connect() as conn:
        rows = conn.execute("SELECT * FROM todo WHERE done = 0 ORDER BY id").fetchall()
    return as_dicts(rows)


def finish_todo(todo_id: int) -> bool:
    with agent_db.write() as conn:
        cursor = conn.execute("UPDATE todo SET done = 1 WHERE id = ? AND done = 0", (todo_id,))
    return cursor.rowcount > 0
