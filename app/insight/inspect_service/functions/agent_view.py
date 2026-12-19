"""One agent seen from the Desk: body, relationships, intentions, turns, diary, memories."""

from __future__ import annotations

import json
from typing import Any

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import (
    bodies,
    items,
    journal,
    observations,
    relationships,
    town,
    turns,
)
from app.mind.memory_service import get_memory_manager
from app.mind.relationship_service import get_relationship_manager
from app.sim.ambition_service import get_ambition_manager
from app.world.item_service import get_item_manager

__all__ = ["detail", "summary", "turn"]


def summary() -> list[dict[str, Any]]:
    found, standing = [], get_relationship_manager().all_standing()
    gone = {b.slug for b in bodies.removed()}
    for profile in agents.profiles():
        if profile.slug in gone:
            continue  # the Overseer took them out
        body = bodies.get(profile.slug)
        found.append({
            "slug": profile.slug, "name": profile.name, "role": profile.role,
            "colour": profile.colour, "home": profile.home,
            "body": body.model_dump() if body else None, "standing": standing.get(profile.slug, 50),
        })  # fmt: skip
    return found


def detail(slug: str) -> dict[str, Any] | None:
    if slug not in agents.slugs():
        return None
    profile = agents.profile(slug)
    body = bodies.get(slug)
    with agents.use(slug):
        memory = get_memory_manager()
        return {
            "slug": slug, "name": profile.name, "role": profile.role, "colour": profile.colour,
            "persona": profile.persona, "temperament": profile.temperament, "model": profile.model,
            "body": body.model_dump() if body else None,
            "items": [i["kind"] for i in items.held(slug)],
            "carry_limit": get_item_manager().carry_limit(slug),
            "standing": get_relationship_manager().standing(slug),
            "stored": [i["kind"] for i in items.held(slug, "home")],
            "relationships": relationships.all_rows(),
            "todo": journal.open_todos(), "soul": journal.soul(), "diary": journal.diary(5),
            "turns": turns.recent(15), "observations": observations.recent(25),
            "memories": [memory.describe(m) for m in memory.all()[-25:]],
            "votes": _votes(slug), "ambitions": get_ambition_manager().view(slug),
        }  # fmt: skip


def _votes(slug: str) -> list[dict[str, Any]]:
    """The villager's last 10 votes, for the Overseer only (villagers never see this)."""
    found = []
    for p in town.proposals(limit=40):
        choice = town.votes_on(p["id"]).get(slug)
        if choice:
            found.append({"proposal": p["id"], "choice": choice})
    return found[:10]


def turn(slug: str, turn_id: int) -> dict[str, Any] | None:
    if slug not in agents.slugs():
        return None
    with agents.use(slug):
        found = turns.get(turn_id)
        if found is None:
            return None
        found["layers"] = json.loads(found["layers"]) if found.get("layers") else []
        found["calls"] = turns.calls_of(turn_id)
    found.pop("history_json", None)
    return found
