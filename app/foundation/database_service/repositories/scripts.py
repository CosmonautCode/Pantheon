"""``scripts``: the Overseer's scheduled and conditional events."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts, dumps, loads

__all__ = ["add", "all_scripts", "due", "update"]

_JSON = ("params", "condition", "on_success", "on_failure")


def _decode(row: dict) -> dict:
    for key in _JSON:
        row[key] = loads(row[key], None)
    return row


def add(title: str, at_round: int, action: str, params: dict, *, repeat_hours: int | None,
        condition: dict | None, check_round: int | None, on_success: dict | None,
        on_failure: dict | None, created_round: int) -> int:  # fmt: skip
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO scripts (title, at_round, repeat_hours, action, params, condition, "
            "check_round, on_success, on_failure, created_round) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (title, at_round, repeat_hours, action, dumps(params),
             dumps(condition) if condition else None, check_round,
             dumps(on_success) if on_success else None,
             dumps(on_failure) if on_failure else None, created_round),
        )  # fmt: skip
    return int(cursor.lastrowid)


def all_scripts() -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT * FROM scripts ORDER BY at_round, id").fetchall()
    return [_decode(r) for r in as_dicts(rows)]


def due(round_no: int) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM scripts WHERE (status = 'scheduled' AND at_round <= ?) "
            "OR (status = 'waiting' AND check_round <= ?) ORDER BY id",
            (round_no, round_no),
        ).fetchall()
    return [_decode(r) for r in as_dicts(rows)]


def update(script_id: int, **values: object) -> None:
    sets = ", ".join(f"{k} = :{k}" for k in values)
    with world_db.write() as conn:
        conn.execute(f"UPDATE scripts SET {sets} WHERE id = :id", {**values, "id": script_id})
