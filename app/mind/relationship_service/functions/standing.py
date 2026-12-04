"""Reputation (plan 14 E19): a villager's public standing, 0 to 100, the average of how every
other living villager regards them (trust, and feeling rescaled to 0 to 100). Cached per hour."""

from __future__ import annotations

import statistics

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, relationships, world_state

__all__ = ["all_standing", "standing"]

_cache: dict[str, object] = {"round": None, "values": {}}


def _regard(row: dict | None) -> float:
    if not row:
        return 50.0
    return (row.get("trust", 50) + (row.get("feeling", 0) + 100) / 2) / 2


def all_standing() -> dict[str, int]:
    round_no = world_state.get_int("round", 0)
    if _cache["round"] == round_no and _cache["values"]:
        return dict(_cache["values"])  # type: ignore[arg-type]
    living = [b.slug for b in bodies.all_bodies() if b.status != "faded"]
    seen: dict[str, list[float]] = {s: [] for s in living}
    for viewer in living:
        if viewer not in agents.slugs():
            continue
        with agents.use(viewer):
            for slug in living:
                if slug != viewer:
                    seen[slug].append(_regard(relationships.get(slug)))
    values = {s: round(statistics.mean(v)) if v else 50 for s, v in seen.items()}
    _cache.update(round=round_no, values=values)
    return dict(values)


def standing(slug: str) -> int:
    return all_standing().get(slug, 50)
