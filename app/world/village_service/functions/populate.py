"""Put the villagers into a new world: bodies at home, two food items, starting skills."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.common_service.agents import AgentProfile
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    custom_items,
    events,
    items,
    relationships,
    world_state,
)
from app.world.map_service import get_map_manager

__all__ = [
    "STARTING_FOOD",
    "STARTING_KIT",
    "STARTING_TIES",
    "arm_watchman",
    "populate",
    "populated",
    "rehome",
]

STARTING_FOOD = ("bread", "apple")
STARTING_KIT = {
    "jonas": ("backpack",),
    "rosa": ("backpack",),
    "moba": ("golf_club",),
}  # a villager's own things
# Ties that exist before the world starts: (a, b, trust, feeling, romance), both ways.
STARTING_TIES = (("finch", "kodi", 85, 85, 90), ("waffles", "finch", 75, 75, 0),
                 ("waffles", "kodi", 75, 75, 0))  # fmt: skip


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
    if bodies.get("jonas") is not None and world_state.get("jonas_backpack_seeded") != "1":
        if not items.count("jonas", "backpack") and not items.count("jonas", "backpack", "home"):
            items.add("backpack", "jonas")
        world_state.set_value("jonas_backpack_seeded", "1")
    if bodies.get("rosa") is not None and world_state.get("rosa_backpack_seeded") != "1":
        if not items.count("rosa", "backpack") and not items.count("rosa", "backpack", "home"):
            items.add("backpack", "rosa")
        world_state.set_value("rosa_backpack_seeded", "1")
    return added


def apply_ties(added: list[str]) -> None:
    """Set the starting ties of villagers who just arrived (both must exist). Run after every
    villager's own store is open."""
    present = {b.slug for b in bodies.all_bodies()}
    for a, b, trust, feeling, romance in STARTING_TIES:
        if (a in added or b in added) and {a, b} <= present:
            for x, y in ((a, b), (b, a)):
                with agents.use(x):
                    relationships.ensure(y)
                    relationships.update(
                        y,
                        trust=trust,
                        feeling=feeling,
                        romance=romance,
                        level="trusted" if trust >= 80 else "friend",
                    )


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
