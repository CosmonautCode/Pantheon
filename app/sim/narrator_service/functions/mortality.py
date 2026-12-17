"""The Overseer's hand on life and death: a villager brought to health 0 dies at once, not at
the next hour, and a villager (or the body of a dead one) can be taken out of the simulation.

Someone taken out is dead, buried and nowhere (``REMOVED``): no list, map or count shows them,
and what still names them finds a dead villager. Their cash goes to the Treasury. They can come
back by boat as a newcomer, with the memories they had.
"""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.models import AWAY, DEAD, REMOVED, Body
from app.foundation.database_service.repositories import bodies, events, items, town
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.needs_service import get_needs_manager

__all__ = ["ACTIONS", "die_if_spent", "remove_villager"]

ACTIONS = ("remove_villager",)
_WHY = "struck down by the will of Themis"


def die_if_spent(slugs: list[str], round_no: int) -> list[str]:
    """Those the Overseer's act left with no health die now. Returns who died."""
    died = []
    for slug in slugs:
        body = bodies.get(slug)
        if body is None or body.is_dead or body.health > 0 or body.status == AWAY:
            continue
        get_disaster_manager().forget(slug)  # a zombie struck down is no longer one
        get_needs_manager().die(body, round_no, _WHY)
        died.append(slug)
    return died


def _chosen(agent: str | None) -> list[Body]:
    """One villager, living or dead; with no name, every dead one."""
    here = [b for b in bodies.all_bodies() if not agents.is_player(b.slug)]
    if not agent:
        found = [b for b in here if b.is_dead]
        if not found:
            raise ValueError("there are no dead to remove")
        return found
    slug = agents.slug_for(agent)
    found = [b for b in here if b.slug == slug]
    if not found:
        raise ValueError(f"no villager called {agent} is in this simulation")
    return found


def _remove(body: Body, round_no: int) -> None:
    get_disaster_manager().forget(body.slug)
    for item in items.held(body.slug):
        items.move(item["id"], None, "ground", body.place)
    if body.credits:
        get_economy_manager().pay(body.slug, "treasury", body.credits, "An estate")
    for office in town.offices():
        if town.holder(office) == body.slug:
            town.set_office(office, None, round_no)
    bodies.update(body.slug, status=DEAD, status_until=None, health=0, place=REMOVED,
                  buried_round=round_no, zero_energy_since=None)  # fmt: skip


def remove_villager(round_no: int, agent: str | None, message: str) -> int:
    """Take one villager, or all the dead, out of the simulation. Returns the event's id."""
    found = _chosen(agent)
    for body in found:
        _remove(body, round_no)
    if len(found) > 1:
        default = f"{len(found)} of the dead are gone from the island, as if they never lay here."
    elif found[0].is_dead:
        default = f"The body of {found[0].name} is gone, as if it never lay here."
    else:
        default = f"{found[0].name} is gone from the island. Nobody saw them leave."
    return events.append(round_no, "overseer_removed", actor="overseer", text=message or default,
                         data={"reach": "village", "slugs": [b.slug for b in found]})  # fmt: skip
