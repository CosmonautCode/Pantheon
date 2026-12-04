"""Put the villagers into a new world: bodies at home, two food items, starting skills."""

from __future__ import annotations

from app.foundation.common_service.agents import AgentProfile
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, items

__all__ = ["STARTING_FOOD", "populate"]

STARTING_FOOD = ("bread", "apple")


def populate(profiles: list[AgentProfile], round_no: int) -> list[str]:
    """Create a body for every villager who has none. Returns the new slugs."""
    added = []
    for profile in profiles:
        if bodies.get(profile.slug) is not None:
            continue
        bodies.insert(
            Body(
                slug=profile.slug,
                name=profile.name,
                role=profile.role,
                home=profile.home,
                place=f"home_{profile.home}",
                skills=dict(profile.skills),
                needs_round=round_no,
            )  # fmt: skip
        )
        for kind in STARTING_FOOD:
            items.add(kind, profile.slug)
        events.append(
            round_no, "arrived", actor=profile.slug, place=f"home_{profile.home}",
            text=f"{profile.name} woke up in house {profile.home}.",
        )  # fmt: skip
        added.append(profile.slug)
    return added
