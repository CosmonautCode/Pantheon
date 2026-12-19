"""The ``ambitions`` table: what each villager wants, and how far they are."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = ["add", "end", "of", "open_", "set_progress"]


def add(slug: str, rank: int, kind: str, target: str, amount: int, why: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO ambitions (slug, rank, kind, target, amount, why, since_round) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (slug, rank, kind, target, amount, why, round_no),
        )
    return int(cursor.lastrowid)


def open_(slug: str | None = None) -> list[dict]:
    """Every open ambition and goal, or one villager's: the ambition first."""
    sql, args = "SELECT * FROM ambitions WHERE status = 'open'", ()
    if slug is not None:
        sql, args = sql + " AND slug = ?", (slug,)
    with world_db.connect() as conn:
        return as_dicts(conn.execute(f"{sql} ORDER BY slug, rank, id", args).fetchall())


def of(slug: str) -> list[dict]:
    """All of one villager's, the newest first."""
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM ambitions WHERE slug = ? ORDER BY id DESC", (slug,)
        ).fetchall()
    return as_dicts(rows)


def set_progress(ambition_id: int, progress: int) -> None:
    with world_db.write() as conn:
        conn.execute("UPDATE ambitions SET progress = ?, best = MAX(best, ?) WHERE id = ?",
                     (progress, progress, ambition_id))  # fmt: skip


def end(ambition_id: int, status: str, round_no: int) -> None:
    """``status``: reached, lost or changed."""
    with world_db.write() as conn:
        conn.execute("UPDATE ambitions SET status = ?, ended_round = ? WHERE id = ?",
                     (status, round_no, ambition_id))  # fmt: skip
