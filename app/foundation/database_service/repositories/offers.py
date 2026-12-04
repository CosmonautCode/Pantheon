"""The ``offers`` table: trades, gifts and requests with escrow (doc 05 section 3)."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import as_dicts, dumps, loads

__all__ = ["create", "get", "open_for", "open_from", "set_status", "expired"]


def _decode(row: dict) -> dict:
    row["give"], row["want"] = loads(row["give"], {}), loads(row["want"], {})
    return row


def create(from_slug: str, to_slug: str | None, give: dict, want: dict, note: str | None,
           round_no: int, expires_round: int) -> int:  # fmt: skip
    with world_db.write() as conn:
        cursor = conn.execute(
            "INSERT INTO offers (from_slug, to_slug, give, want, note, created_round, "
            "expires_round) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (from_slug, to_slug, dumps(give), dumps(want), note, round_no, expires_round),
        )
    return int(cursor.lastrowid)


def get(offer_id: int) -> dict | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM offers WHERE id = ?", (offer_id,)).fetchone()
    return _decode(dict(row)) if row else None


def open_for(slug: str) -> list[dict]:
    """Open offers made to ``slug``, and public ones (Market board) not made by them."""
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM offers WHERE status = 'open' AND (to_slug = ? OR "
            "(to_slug IS NULL AND from_slug != ?)) ORDER BY id",
            (slug, slug),
        ).fetchall()
    return [_decode(r) for r in as_dicts(rows)]


def open_from(slug: str) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM offers WHERE status = 'open' AND from_slug = ? ORDER BY id", (slug,)
        ).fetchall()
    return [_decode(r) for r in as_dicts(rows)]


def set_status(offer_id: int, status: str, *, only_if: str = "open") -> bool:
    """Change the status once; returns False when it was not ``only_if`` (raced or closed)."""
    with world_db.write() as conn:
        cursor = conn.execute(
            "UPDATE offers SET status = ? WHERE id = ? AND status = ?", (status, offer_id, only_if)
        )
    return cursor.rowcount > 0


def expired(round_no: int) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT * FROM offers WHERE status = 'open' AND expires_round <= ?", (round_no,)
        ).fetchall()
    return [_decode(r) for r in as_dicts(rows)]
