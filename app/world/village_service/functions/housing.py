"""Who lives where (doc 34 section 3): houses, residents, and villagers with no home.

A house is a number on the body (``Body.home``); ``0`` means no home. A dead villager's house
counts as empty: a newcomer may move in, and the dead villager's things stay there, owned by
it. A villager with no home must find one within ``LEAVE_AFTER`` hours, or it leaves the island
on the next boat.
"""

from __future__ import annotations

import json

from app.foundation.database_service.models import AWAY
from app.foundation.database_service.repositories import bodies, events, world_state
from app.world.map_service import get_map_manager

__all__ = ["LEAVE_AFTER", "empty_houses", "homeless", "leave_if_overdue", "move_in",
           "name_houses", "residents", "settle"]  # fmt: skip

LEAVE_AFTER = 48  # hours with no home before the villager leaves the island


def _houses() -> list[int]:
    return sorted(int(p.key.split("_")[1]) for p in get_map_manager().places()
                  if p.key.startswith("home_"))  # fmt: skip


def residents(home: int) -> list[str]:
    """The living villagers on the island whose house this is."""
    return [b.slug for b in bodies.all_bodies()
            if b.home == home and not b.is_dead and b.status != AWAY]  # fmt: skip


def name_houses() -> None:
    """Call each house after the living villagers on the island who live there."""
    found: dict[int, list[str]] = {}
    for body in sorted(bodies.all_bodies(), key=lambda b: b.name):
        if body.home and not body.is_dead and body.status != AWAY:
            found.setdefault(body.home, []).append(body.first_name)
    get_map_manager().name_houses(found)


def empty_houses() -> list[int]:
    return [h for h in _houses() if not residents(h)]


def _homeless() -> dict[str, int]:
    return json.loads(world_state.get("homeless_since") or "{}")


def homeless() -> dict[str, int]:
    """``{slug: round it lost its home}`` for every villager with no home."""
    return _homeless()


def move_in(slug: str, home: int, round_no: int) -> None:
    """``home`` 0: the villager has no home from ``round_no``."""
    bodies.update(slug, home=home)
    found = _homeless()
    if home:
        found.pop(slug, None)
    else:
        found.setdefault(slug, round_no)
    world_state.set_value("homeless_since", json.dumps(found))
    if home:
        name_houses()  # the house is called after its new resident now
        place = get_map_manager().place(f"home_{home}")
        house = place.name if place else f"house {home}"
        events.append(round_no, "moved_in", actor=slug, place=f"home_{home}",
                      text=f"{bodies.get(slug).name} moved into {house}.")  # fmt: skip


def settle(round_no: int) -> list[str]:
    """Each hour: a villager with no home moves into a house that has become empty."""
    moved = []
    for slug in list(_homeless()):
        body, empty = bodies.get(slug), empty_houses()
        if body is None or body.is_dead or body.status == AWAY or body.home or not empty:
            continue
        move_in(slug, empty[0], round_no)
        moved.append(slug)
    return moved


def leave_if_overdue(round_no: int, boat_in: bool) -> list[str]:
    """When the boat is in: a villager homeless for ``LEAVE_AFTER`` hours leaves on it."""
    if not boat_in:
        return []
    gone = []
    found = _homeless()
    for slug, since in list(found.items()):
        body = bodies.get(slug)
        if body is None or body.is_dead or body.home:
            found.pop(slug)
            continue
        if round_no - since < LEAVE_AFTER:
            continue
        bodies.update(slug, status=AWAY, place="port")
        events.append(round_no, "left_island", actor=slug, place="port",
                      text=f"{body.name} found no home and left the island on the boat.",
                      data={"reach": "village"})  # fmt: skip
        found.pop(slug)
        gone.append(slug)
    world_state.set_value("homeless_since", json.dumps(found))
    return gone
