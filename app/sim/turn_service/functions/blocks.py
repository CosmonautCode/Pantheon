"""Who avoids whom: an agent's ``avoid`` stops the other's deeds from triggering reactions."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db

__all__ = ["avoids"]


def avoids(slug: str, other: str | None) -> bool:
    if other is None:
        return False
    with world_db.connect() as conn:
        row = conn.execute(
            "SELECT 1 FROM avoids WHERE slug = ? AND other = ?", (slug, other)
        ).fetchone()
    return row is not None
