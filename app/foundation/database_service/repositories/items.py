"""The ``items`` table: what each agent carries, stores at home, or has in escrow."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts

__all__ = ["add", "count", "get", "held", "holders", "move", "take_one"]

_BEST = "CASE quality WHEN 'fine' THEN 0 WHEN 'good' THEN 1 ELSE 2 END"


def add(kind: str, owner: str | None, *, held_in: str = "hand", place: str | None = None,
        quality: str = "plain") -> int:  # fmt: skip
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO items (kind, owner, held_in, place, quality) VALUES (?, ?, ?, ?, ?)",
            (kind, owner, held_in, place, quality),
        )
    return int(cursor.lastrowid)


def held(owner: str, held_in: str = "hand") -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM items WHERE owner = ? AND held_in = ? ORDER BY id", (owner, held_in)
        ).fetchall()
    return as_dicts(rows)


def count(owner: str, kind: str | None = None, held_in: str = "hand") -> int:
    return sum(1 for item in held(owner, held_in) if kind is None or item["kind"] == kind)


def holders(kind: str) -> list[str]:
    """Who has one of `kind` in hand."""
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT DISTINCT owner FROM items WHERE kind = ? AND held_in = 'hand' "
            "AND owner IS NOT NULL", (kind,),
        ).fetchall()  # fmt: skip
    return [row["owner"] for row in rows]


def take_one(owner: str, kind: str, held_in: str = "hand") -> int | None:
    """The id of one item of ``kind`` the owner has there, the best made first, or ``None``."""
    with world_db.connect() as conn:
        row = conn.execute(
            "SELECT id FROM items WHERE owner = ? AND kind = ? AND held_in = ? "
            f"ORDER BY {_BEST}, id LIMIT 1",
            (owner, kind, held_in),
        ).fetchone()
    return int(row["id"]) if row else None


def get(item_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
    return dict(row) if row else None


def move(item_id: int, owner: str | None, held_in: str, place: str | None = None) -> None:
    """Give the item a new owner and location. ``owner=None, held_in='gone'`` destroys it."""
    with world_db.write() as conn:
        conn.execute(
            "UPDATE items SET owner = ?, held_in = ?, place = ? WHERE id = ?",
            (owner, held_in, place, item_id),
        )
