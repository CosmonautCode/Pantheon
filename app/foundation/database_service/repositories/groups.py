"""``groups`` and ``group_members``: members, and invitations not yet answered."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = ["add", "get", "members", "of", "remove", "set_member"]


def add(founder: str, name: str, purpose: str, round_no: int) -> int:
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO groups (founder, name, purpose, round) VALUES (?, ?, ?, ?)",
            (founder, name, purpose, round_no),
        )
        conn.execute(
            "INSERT INTO group_members (group_id, slug) VALUES (?, ?)", (cursor.lastrowid, founder)
        )
    return int(cursor.lastrowid)


def get(group_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM groups WHERE id = ?", (group_id,)).fetchone()
    return dict(row) if row else None


def set_member(group_id: int, slug: str, status: str) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO group_members (group_id, slug, status) VALUES (?, ?, ?) "
            "ON CONFLICT(group_id, slug) DO UPDATE SET status = excluded.status",
            (group_id, slug, status),
        )


def remove(group_id: int, slug: str) -> bool:
    with world_db.write() as conn:
        cursor = conn.execute(
            "DELETE FROM group_members WHERE group_id = ? AND slug = ?", (group_id, slug)
        )
    return cursor.rowcount > 0


def members(group_id: int, status: str = "member") -> list[str]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT slug FROM group_members WHERE group_id = ? AND status = ?", (group_id, status)
        ).fetchall()
    return [r["slug"] for r in rows]


def of(slug: str, status: str = "member") -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT g.* FROM groups g JOIN group_members m ON m.group_id = g.id "
            "WHERE m.slug = ? AND m.status = ? ORDER BY g.id",
            (slug, status),
        ).fetchall()
    return as_dicts(rows)
