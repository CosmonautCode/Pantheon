"""Put the villagers into a new world: bodies at home, two food items, starting skills."""

from __future__ import annotations

from app.foundation.common_service.agents import AgentProfile
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, items
from app.world.map_service import get_map_manager

__all__ = ["STARTING_FOOD", "populate", "populated", "rehome"]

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


def rehome() -> list[str]:
    """Send anyone standing at a place that no longer exists (the old Pond) home."""
    moved = []
    for body in bodies.all_bodies():
        if get_map_manager().place(body.place) is None:
            bodies.update(body.slug, place=body.home_place)
            moved.append(body.slug)
    return moved


def populated() -> bool:
    return bool(bodies.all_bodies())
