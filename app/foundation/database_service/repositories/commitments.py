"""``promises``, ``loans`` and ``jobs`` (doc 05 section 4)."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = ["add", "get", "involving", "overdue", "update"]

_TABLES = {"promises", "loans", "jobs"}
_INSERT = {
    "promises": ("from_slug", "to_slug", "what", "by_round", "created_round"),
    "loans": ("lender", "borrower", "amount", "due_round", "created_round"),
    "jobs": ("poster", "task", "reward", "created_round"),
}
_PEOPLE = {
    "promises": ("from_slug", "to_slug"),
    "loans": ("lender", "borrower"),
    "jobs": ("poster", "taker"),
}
_DUE = {"promises": "by_round", "loans": "due_round"}


def _check(table: str) -> None:
    if table not in _TABLES:
        raise ValueError(table)


def add(table: str, **values: object) -> int:
    _check(table)
    names = _INSERT[table]
    with world_db.write() as conn:
        cursor = conn.execute(
            f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join('?' for _ in names)})",
            tuple(values[n] for n in names),
        )
    return int(cursor.lastrowid)


def get(table: str, row_id: int) -> dict | None:
    _check(table)
    with world_db.connect() as conn:
        row = conn.execute(f"SELECT * FROM {table} WHERE id = ?", (row_id,)).fetchone()
    return dict(row) if row else None


def update(table: str, row_id: int, *, only_if: str | None = None, **values: object) -> bool:
    _check(table)
    sets = ", ".join(f"{name} = :{name}" for name in values)
    sql = f"UPDATE {table} SET {sets} WHERE id = :id"
    if only_if is not None:
        sql += " AND status = :only_if"
    with world_db.write() as conn:
        cursor = conn.execute(sql, {**values, "id": row_id, "only_if": only_if})
    return cursor.rowcount > 0


def involving(table: str, slug: str, statuses: tuple[str, ...]) -> list[dict]:
    _check(table)
    a, b = _PEOPLE[table]
    marks = ", ".join("?" for _ in statuses)
    with world_db.connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE ({a} = ? OR {b} = ?) AND status IN ({marks}) ORDER BY id",
            (slug, slug, *statuses),
        ).fetchall()
    return as_dicts(rows)


def overdue(table: str, round_no: int, statuses: tuple[str, ...]) -> list[dict]:
    _check(table)
    marks = ", ".join("?" for _ in statuses)
    with world_db.connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM {table} WHERE {_DUE[table]} < ? AND status IN ({marks})",
            (round_no, *statuses),
        ).fetchall()
    return as_dicts(rows)
