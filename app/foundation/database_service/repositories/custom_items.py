"""``custom_items``: the Overseer's own item kinds."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts, dumps, loads

__all__ = ["all_items", "delete", "get", "save"]


def _decode(row: dict) -> dict:
    row["effects"] = loads(row["effects"], {})
    row["target_effects"] = loads(row["target_effects"], {})
    row["consumed"], row["boat"] = bool(row["consumed"]), bool(row["boat"])
    return row


def save(kind: str, name: str, price: int, about: str, effects: dict, target_effects: dict,
         consumed: bool, boat: bool) -> None:  # fmt: skip
    with world_db.write() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO custom_items (kind, name, price, about, effects, "
            "target_effects, consumed, boat) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (kind, name, price, about, dumps(effects), dumps(target_effects), int(consumed),
             int(boat)),
        )  # fmt: skip


def get(kind: str) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM custom_items WHERE kind = ?", (kind,)).fetchone()
    return _decode(dict(row)) if row else None


def all_items() -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT * FROM custom_items ORDER BY kind").fetchall()
    return [_decode(r) for r in as_dicts(rows)]


def delete(kind: str) -> bool:
    """Remove the kind and every one of it in the world."""
    with world_db.write() as conn:
        gone = conn.execute("DELETE FROM custom_items WHERE kind = ?", (kind,)).rowcount
        conn.execute("DELETE FROM items WHERE kind = ?", (kind,))
    return bool(gone)
