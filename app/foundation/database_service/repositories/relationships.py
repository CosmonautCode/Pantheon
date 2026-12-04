"""The agent's ``relationships`` to other agents and their ``relationship_events``."""

from __future__ import annotations

from app.foundation.database_service.functions import agent_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = ["all_rows", "ensure", "events_with", "get", "log_event", "update"]

_FIELDS = {
    "trust", "feeling", "level", "opinion", "interactions", "since_review", "last_seen_place",
    "last_seen_round", "notes", "romance",
}  # fmt: skip


def ensure(other: str) -> None:
    with agent_db.write() as conn:
        conn.execute("INSERT OR IGNORE INTO relationships (other) VALUES (?)", (other,))


def get(other: str) -> dict | None:
    with agent_db.connect() as conn:
        row = conn.execute("SELECT * FROM relationships WHERE other = ?", (other,)).fetchone()
    return dict(row) if row else None


def all_rows() -> list[dict]:
    with agent_db.connect() as conn:
        rows = conn.execute("SELECT * FROM relationships ORDER BY trust DESC").fetchall()
    return as_dicts(rows)


def update(other: str, **fields: object) -> None:
    unknown = set(fields) - _FIELDS
    if unknown:
        raise ValueError(f"unknown relationship fields: {sorted(unknown)}")
    ensure(other)
    sets = ", ".join(f"{name} = :{name}" for name in fields)
    with agent_db.write() as conn:
        conn.execute(f"UPDATE relationships SET {sets} WHERE other = :other", {**fields,
                     "other": other})  # fmt: skip


def log_event(
    other: str, round_no: int, kind: str, trust_delta: int, feeling_delta: int, reason: str
) -> None:
    with agent_db.write() as conn:
        conn.execute(
            "INSERT INTO relationship_events "
            "(other, round, kind, trust_delta, feeling_delta, reason) VALUES (?, ?, ?, ?, ?, ?)",
            (other, round_no, kind, trust_delta, feeling_delta, reason),
        )


def events_with(other: str, limit: int = 20) -> list[dict]:
    with agent_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM relationship_events WHERE other = ? ORDER BY id DESC LIMIT ?",
            (other, limit),
        ).fetchall()
    return list(reversed(as_dicts(rows)))
