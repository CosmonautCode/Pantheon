"""Halden as an island nation (point 14): one city-state, led by its mayor.

Shaped for more islands later: ``nations`` is a mapping by id; today there is one, "halden".
The mayor may make small changes alone (decision D): tax up to 10%, spending up to £20 at a
time, appointing the constable and the treasurer. Anything bigger goes to a vote.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.database_service.repositories import town, world_state

__all__ = ["MAX_SOLO_SPEND", "MAX_SOLO_TAX", "get", "laws_lines", "seed_offices", "set_value"]

MAX_SOLO_TAX, MAX_SOLO_SPEND = defaults.MAX_SOLO_TAX, defaults.MAX_SOLO_SPEND
_DEFAULT = defaults.NATION


def _all() -> dict[str, dict]:
    return json.loads(world_state.get("nations") or "{}") or {"halden": dict(_DEFAULT)}


def get(nation: str = "halden") -> dict:
    found = dict(_all().get(nation, _DEFAULT))
    found["leader"] = town.holder("mayor")
    return found


def set_value(key: str, value: object, nation: str = "halden") -> dict:
    nations = _all()
    nations.setdefault(nation, dict(_DEFAULT))[key] = value
    world_state.set_value("nations", json.dumps(nations))
    return get(nation)


def laws_lines() -> list[str]:
    n = get()
    leader = n["leader"] or "nobody yet (elect a mayor at the Town Hall)"
    return [f"{n['name']} is an {n['kind']}. Its leader is the mayor: {leader}. "
            f"Tax on wages: {n['tax_rate']}%, paid into the Treasury."]  # fmt: skip


def seed_offices(round_no: int) -> None:
    """Once per world: the offices filled when it starts, if still vacant (Waffles, treasurer)."""
    if world_state.get("offices_seeded"):
        return
    for office, slug in defaults.STARTING_OFFICES.items():
        if not town.holder(office):
            town.set_office(office, slug, round_no)
    world_state.set_value("offices_seeded", "1")
