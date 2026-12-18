"""A newcomer from the character library arrives by boat (doc 34 section 3).

Only a villager who is not in this simulation: a library one (a built-in one that was not
chosen, or one of yours), or one the Overseer took out, who comes back with the memories they
had. It arrives on the pier with this simulation's starting cash and food, takes an empty house,
or has no home until it finds one (``village_service/functions/housing.py``). A charter boat is
drawn at the pier for an hour.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

from app import defaults
from app.config import Settings
from app.fleet.library_service import get_library_manager
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import arrival
from app.foundation.common_service.agents import PLAYER, AgentProfile
from app.foundation.database_service.repositories import bodies, events, world_state
from app.sim.turn_service import get_turn_manager
from app.world.village_service import get_village_manager

__all__ = ["CHARTER_HOURS", "bring", "candidates"]

CHARTER_HOURS = 1


def candidates(library: Path) -> list[dict]:
    """Villagers who are not in this simulation now: from the library, or taken out of it."""
    present = {b.slug for b in bodies.all_bodies()}
    found = {a.slug: a for a in [*bodies.removed(), *get_library_manager().agents(library)]}
    return [{"slug": a.slug, "name": a.name, "role": a.role}
            for a in found.values() if a.slug not in present and a.slug != PLAYER]  # fmt: skip


def _profile(library: Path, slug: str) -> AgentProfile:
    known = {p.slug: p for p in get_registry_manager().agents(enabled_only=False)}
    if slug in known:
        return known[slug]
    found = get_library_manager().profiles(library, [slug])
    if not found:
        raise ValueError(f"there is no villager called {slug} in the library")
    return found[0]


def _partner_home(slug: str) -> int:
    """The house of a living partner (a starting tie with romance), so a couple live together."""
    living = {b.slug: b for b in bodies.living()}
    for a, b, _trust, _feeling, romance in defaults.STARTING_TIES:
        other = b if a == slug else a if b == slug else None
        if romance and other in living and living[other].home:
            return living[other].home
    return 0


def bring(own: Settings, library: Path, slug: str) -> dict:
    """``own``: the open simulation's settings (its agents' folders). Raises ``ValueError`` for
    a villager who is unknown or already in this simulation."""
    if slug == PLAYER or slug in {b.slug for b in bodies.all_bodies()}:
        raise ValueError(f"{slug} is already in this simulation")
    village = get_village_manager()
    round_no = village.current_round()
    empty = village.empty_houses()
    home = _partner_home(slug) or (empty[0] if empty else 0)
    profile = dataclasses.replace(_profile(library, slug), home=home)
    if bodies.get(slug) is not None:
        bodies.delete(slug)  # taken out before: they start again
    arrival.add_villager(own, profile)
    bodies.update(slug, place="port")
    village.move_in(slug, home, round_no)
    village.apply_ties([slug])  # a newcomer's starting ties (Crash and Moba) hold here too
    world_state.set_value("charter_until", round_no + CHARTER_HOURS)
    events.append(round_no, "newcomer_arrived", actor=slug, place="port",
                  text=f"A boat brought a newcomer: {profile.name}, {profile.role}.",
                  data={"reach": "village"})  # fmt: skip
    get_turn_manager().clear_ending()
    get_turn_manager().deliver()  # the map shows it now, also while paused
    return {"slug": slug, "home": home}
