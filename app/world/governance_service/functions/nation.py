"""The island as a nation (point 14), led by its governor. The stored office key stays "mayor".
Its name follows its government (the user's choice of 2026-12-23): the Lemonos Republic, the
Greater Lemonos State under a dictatorship, the People's Union of Lemonos under communism. A name
the governor gave it (``rename_nation``) stays, whatever the government.

Shaped for more islands later: ``nations`` is a mapping by id; today there is one, "halden".
The governor may make small changes alone (decision D): tax up to 10%, spending up to €20 at a
time, appointing the constable and the treasurer. Anything bigger goes to a vote.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import town, world_state
from app.world.village_service import get_village_manager

__all__ = ["BASE", "get", "laws_lines", "set_value"]

BASE = "Lemonos"
# government style: (name, kind); any other style is a republic
_STYLED = {"dictatorship": ("Greater {base} State", "island state under one ruler"),
           "communism": ("People's Union of {base}", "island people's union")}  # fmt: skip
_REPUBLIC = ("{base} Republic", "island republic")
_AUTO = {name.format(base=BASE) for name, _kind in (*_STYLED.values(), _REPUBLIC)}


def _all() -> dict[str, dict]:
    return json.loads(world_state.get("nations") or "{}") or {"halden": dict(defaults.NATION)}


def get(nation: str = "halden") -> dict:
    found = dict(_all().get(nation, defaults.NATION))
    found["leader"] = town.holder("mayor")
    if found["name"] in _AUTO:  # not a name the governor chose: it follows the government
        name, kind = _STYLED.get(get_village_manager().government_style(), _REPUBLIC)
        found.update(name=name.format(base=BASE), kind=kind)
    return found


def set_value(key: str, value: object, nation: str = "halden") -> dict:
    nations = _all()
    nations.setdefault(nation, dict(defaults.NATION))[key] = value
    world_state.set_value("nations", json.dumps(nations))
    return get(nation)


def laws_lines() -> list[str]:
    n = get()
    leader = n["leader"] or "nobody yet (elect a governor at the Government Hall)"
    if leader in agents.slugs():
        leader = agents.name_of(leader)  # the name, not the slug
    return [f"{n['name']} is an {n['kind']}. Its leader is the governor: {leader}. "
            f"Tax on wages: {n['tax_rate']}%, paid into the Treasury."]  # fmt: skip
