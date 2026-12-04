"""Halden as an island nation (point 14): one city-state, led by its mayor.

Shaped for more islands later: ``nations`` is a mapping by id; today there is one, "halden".
The mayor may make small changes alone (decision D): tax up to 10%, spending up to £20 at a
time, appointing the constable and the treasurer. Anything bigger goes to a vote.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import town, world_state

__all__ = ["MAX_SOLO_SPEND", "MAX_SOLO_TAX", "get", "laws_lines", "set_value"]

MAX_SOLO_TAX, MAX_SOLO_SPEND = 10, 20
_DEFAULT = {"id": "halden", "name": "Halden", "kind": "island city-state", "tax_rate": 0,
            "flag": "#2b8fd6"}  # fmt: skip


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
