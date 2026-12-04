"""Put the villagers into a new world: bodies at home, two food items, starting skills."""

from __future__ import annotations

from app.foundation.common_service.agents import AgentProfile
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    custom_items,
    events,
    items,
    world_state,
)
from app.world.map_service import get_map_manager

__all__ = ["STARTING_FOOD", "STARTING_KIT", "arm_watchman", "populate", "populated", "rehome"]

STARTING_FOOD = ("bread", "apple")
STARTING_KIT = {"moba": ("golf_club",)}  # a villager's own things on arrival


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
        for kind in (*STARTING_FOOD, *STARTING_KIT.get(profile.slug, ())):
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


PISTOL = "m-9_pistol"


def arm_watchman() -> bool:
    """Once per world: the watchman carries an M-9 pistol. A shot kills (see use_on)."""
    rex = bodies.get("rex")
    if rex is None or world_state.get("watchman_armed"):
        return False
    if custom_items.get(PISTOL) is None:
        custom_items.save(PISTOL, "M-9 pistol", 400, "a loaded M-9 pistol; a shot kills",
                          {}, {"health": -100}, False, False)  # fmt: skip
    items.add(PISTOL, rex.slug)
    world_state.set_value("watchman_armed", "1")
    return True
