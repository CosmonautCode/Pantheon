"""Justice tables: ``complaints`` and ``statements``."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = [
    "add_complaint", "add_statement", "complaints", "get", "rule", "set_status", "statements_on",
]  # fmt: skip


def add_complaint(filer: str, accused: str, what: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO complaints (filer, accused, what, round) VALUES (?, ?, ?, ?)",
            (filer, accused, what, round_no),
        )
    return int(cursor.lastrowid)


def complaints(status: str | None = None, limit: int = 50) -> list[dict]:
    sql, args = "SELECT * FROM complaints", ()
    if status:
        sql, args = sql + " WHERE status = ?", (status,)
    with world_db.connect() as conn:
        rows = conn.execute(f"{sql} ORDER BY id DESC LIMIT ?", (*args, limit)).fetchall()
    return as_dicts(rows)


def rule(complaint_id: int, status: str, ruling: str, round_no: int) -> bool:
    with world_db.write() as conn:
        cursor = conn.execute(
            "UPDATE complaints SET status = ?, ruling = ?, ruled_round = ? "
            "WHERE id = ? AND status = 'open'",
            (status, ruling, round_no, complaint_id),
        )
    return cursor.rowcount > 0


def add_statement(complaint_id: int, author: str, text: str, round_no: int) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO statements (complaint_id, author, text, round) VALUES (?, ?, ?, ?)",
            (complaint_id, author, text, round_no),
        )


def statements_on(complaint_id: int) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM statements WHERE complaint_id = ? ORDER BY id", (complaint_id,)
        ).fetchall()
    return as_dicts(rows)


def get(complaint_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM complaints WHERE id = ?", (complaint_id,)).fetchone()
    return dict(row) if row else None


def set_status(complaint_id: int, status: str) -> None:
    with world_db.write() as conn:
        conn.execute("UPDATE complaints SET status = ? WHERE id = ?", (status, complaint_id))
