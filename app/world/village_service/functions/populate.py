"""Put the villagers into a new world: bodies at home, two food items, starting skills."""

from __future__ import annotations

from app import defaults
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
from app.mind.relationship_service import get_relationship_manager
from app.world.map_service import get_map_manager

__all__ = [
    "arm_watchman",
    "populate",
    "populated",
    "rehome",
]


def populate(profiles: list[AgentProfile], round_no: int) -> list[str]:
    """Create a body for every villager who has none. Returns the new slugs."""
    added = []
    for profile in profiles:
        if bodies.get(profile.slug) is not None:
            continue
        start = f"home_{profile.home}" if profile.home else "port"  # no home: on the pier
        bodies.insert(
            Body(
                slug=profile.slug,
                name=profile.name,
                role=profile.role,
                home=profile.home,
                place=start,
                skills=dict(profile.skills),
                needs_round=round_no,
                **defaults.BODY,  # this simulation's starting health, energy, cash and so on
            )  # fmt: skip
        )
        for kind in (*defaults.STARTING_FOOD, *defaults.STARTING_KIT.get(profile.slug, ())):
            items.add(kind, profile.slug)
        events.append(
            round_no, "arrived", actor=profile.slug, place=start,
            text=f"{profile.name} woke up at home." if profile.home
            else f"{profile.name} stepped onto the pier.",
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
    for a, b, trust, feeling, romance in defaults.STARTING_TIES:
        if (a in added or b in added) and {a, b} <= present:
            for x, y in ((a, b), (b, a)):
                with agents.use(x):
                    relationships.ensure(y)
                    relationships.update(
                        y,
                        trust=trust,
                        feeling=feeling,
                        romance=romance,
                        level=get_relationship_manager().level_of(trust),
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
    return bool(bodies.all_bodies() or bodies.removed())


REVOLVER = "revolver"


def arm_watchman() -> bool:
    """Once per world: Rex, the constable, carries a loaded revolver. A shot kills (see use_on)."""
    rex = bodies.get("rex")
    if rex is None or world_state.get("watchman_armed"):
        return False
    if custom_items.get(REVOLVER) is None:
        custom_items.save(REVOLVER, "revolver", 400, "a loaded six-shot revolver; a shot kills",
                          {}, {"health": -100}, False, False)  # fmt: skip
    items.add(REVOLVER, rex.slug)
    world_state.set_value("watchman_armed", "1")
    return True
