"""The ``bodies`` table: where each agent is and how it is."""

from __future__ import annotations

import json

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.models.body import AWAY, DEAD, REMOVED, STATS, Body

__all__ = [
    "add_stats", "all_bodies", "at_place", "dead_at", "delete", "get", "insert", "living",
    "removed", "update",
]  # fmt: skip

_JSON_FIELDS = {"skills", "collapses"}


def _encode(field: str, value: object) -> object:
    if field in _JSON_FIELDS:
        return json.dumps(value)
    if isinstance(value, bool):
        return int(value)
    return value


def insert(body: Body) -> None:
    data = body.model_dump()
    names = ", ".join(data)
    marks = ", ".join(f":{name}" for name in data)
    values = {name: _encode(name, value) for name, value in data.items()}
    with world_db.write() as conn:
        conn.execute(f"INSERT OR IGNORE INTO bodies ({names}) VALUES ({marks})", values)


def get(slug: str) -> Body | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT * FROM bodies WHERE slug = ?", (slug,)).fetchone()
    return Body.model_validate(dict(row)) if row else None


def _rows() -> list[Body]:
    with world_db.connect() as conn:
        rows = conn.execute("SELECT * FROM bodies ORDER BY home").fetchall()
    return [Body.model_validate(dict(row)) for row in rows]


def all_bodies() -> list[Body]:
    """Everyone in the simulation, living and dead, but not those the Overseer took out."""
    return [b for b in _rows() if b.place != REMOVED]


def removed() -> list[Body]:
    """Those the Overseer took out of the simulation."""
    return [b for b in _rows() if b.place == REMOVED]


def delete(slug: str) -> None:
    with world_db.write() as conn:
        conn.execute("DELETE FROM bodies WHERE slug = ?", (slug,))


def living() -> list[Body]:
    """Every villager who has not died."""
    return [b for b in all_bodies() if b.status != DEAD]


def at_place(place: str) -> list[Body]:
    """The living at ``place``. The user's villager is not there while away (plan 27)."""
    return [b for b in living() if b.place == place and b.status != AWAY]


def dead_at(place: str, *, buried: bool = False) -> list[Body]:
    """The bodies lying at ``place`` (``buried=False``), or buried there."""
    return [b for b in all_bodies() if b.is_dead and b.place == place and b.is_buried == buried]


def update(slug: str, **fields: object) -> None:
    unknown = set(fields) - set(Body.model_fields)
    if unknown:
        raise ValueError(f"unknown body fields: {sorted(unknown)}")
    if not fields:
        return
    sets = ", ".join(f"{name} = :{name}" for name in fields)
    values = {name: _encode(name, value) for name, value in fields.items()}
    with world_db.write() as conn:
        conn.execute(f"UPDATE bodies SET {sets} WHERE slug = :slug", {**values, "slug": slug})


def add_stats(slug: str, **deltas: int) -> Body:
    """Add to stats (clamped 0 to 100) and credits (at least 0). Returns the new body."""
    for name in deltas:
        if name not in (*STATS, "credits"):
            raise ValueError(f"not a stat: {name}")
    with world_db.write() as conn:
        for name, delta in deltas.items():
            top = "1000000" if name == "credits" else "100"
            conn.execute(
                f"UPDATE bodies SET {name} = MAX(0, MIN({top}, {name} + ?)) WHERE slug = ?",
                (int(delta), slug),
            )
    body = get(slug)
    if body is None:
        raise KeyError(slug)
    return body
