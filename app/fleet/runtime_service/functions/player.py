"""The user's own villager joins and leaves the island (plan 27).

Joining adds the villager to the simulation's registry, so a save keeps them. They get a body
at a free house, their own store, and a place in every villager's relationships. Leaving sets
the status ``away``: no turns, no needs, and nobody sees them until they join again.
"""

from __future__ import annotations

import re

from app.config import Settings
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import world
from app.foundation.common_service import agents
from app.foundation.common_service.agents import PLAYER, AgentProfile
from app.foundation.database_service.models import AWAY
from app.foundation.database_service.repositories import bodies, events, relationships
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["ROLE", "join", "leave"]

ROLE = "a newcomer to the island"
_COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")


def _free_home(others: list[AgentProfile]) -> int:
    """The first house nobody lives in, else the last house (shared)."""
    homes = sorted(int(p.key.split("_")[1]) for p in get_map_manager().places()
                   if p.key.startswith("home_"))  # fmt: skip
    if not homes:
        raise ValueError("this map has no houses")
    taken = {p.home for p in others if p.slug != PLAYER}
    return next((h for h in homes if h not in taken), homes[-1])


def join(settings: Settings, name: str, colour: str) -> dict:
    """Bring the user's villager onto the island, or back from away. Returns their slug and
    house."""
    name = " ".join(name.split())[:40]
    # Tools find villagers by full or first name, so neither may match a villager's.
    taken = {n for p in agents.profiles() if p.slug != PLAYER
             for n in (p.name.lower(), p.name.split()[0].lower(), p.slug)}  # fmt: skip
    if not name or {name.lower(), name.split()[0].lower()} & taken:
        raise ValueError("choose a name whose first name no villager has")
    if not _COLOUR.match(colour):
        raise ValueError("the colour must look like #a1b2c3")
    registry = get_registry_manager()
    known = registry.agents(enabled_only=False)
    before = next((p for p in known if p.slug == PLAYER), None)
    home = before.home if before else _free_home(known)
    profile = AgentProfile(slug=PLAYER, name=name, role=ROLE, home=home, colour=colour)
    registry.add_agent(profile)
    agents.register(registry.agents())
    village = get_village_manager()
    round_no = village.current_round()
    village.populate([profile])
    world.open_agent(settings, profile, agents.slugs())
    for other in agents.slugs():
        if other != PLAYER:
            with agents.use(other):
                relationships.ensure(PLAYER)
    body = bodies.get(PLAYER)
    if body is not None and body.status == AWAY:
        bodies.update(PLAYER, status="awake", place=body.home_place, needs_round=round_no)
        events.append(round_no, "arrived", actor=PLAYER, place=body.home_place,
                      text=f"{name} came back to the island.")  # fmt: skip
    if body is not None and body.name != name:
        bodies.update(PLAYER, name=name)
    return {"slug": PLAYER, "home": home}


def leave() -> None:
    """Take the user's villager off the island for now. The caller ends any open turn first."""
    body = bodies.get(PLAYER)
    if body is None or body.is_dead or body.status == AWAY:
        raise ValueError("you are not on the island")
    round_no = get_village_manager().current_round()
    events.append(round_no, "left", actor=PLAYER, place=body.place,
                  text=f"{body.name} left the island for a while.")  # fmt: skip
    bodies.update(PLAYER, status=AWAY, place=body.home_place)
