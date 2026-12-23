"""Building contracts (doc 35 section 2). Only the government builds: a passed ``construction``
proposal opens a contract and the Treasury sets its budget aside.

1. Site: the server offers up to three free sites; the foreman picks one. A building site (a
   real place, ``site_<n>``) appears on the map. A rebuild uses the destroyed place itself.
2. Materials: anyone delivers construction material and parts; the budget pays them the Market
   price. Work cannot get ahead of the materials delivered.
3. Work: each hour worked at the site counts one hour (the foreman's count one and a half) and
   pays the wage from the budget.
4. Done: the site becomes the place (or the ruin stands again at condition 100). What is left of
   the budget goes back to the Treasury.

State: ``world_state["build_contracts"]`` [contract]. A contract is a plain dict (see ``open_``).
"""

from __future__ import annotations

import json

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import events, world_state
from app.world.construction_service.functions import kinds, place_add, site_names, sites
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "PRICES", "active", "all_", "check", "choose_site", "deliver", "finish", "get", "open_",
    "progress", "put", "work_hour",
]  # fmt: skip

PRICES = {"construction_material": 4, "parts": 3}  # what a delivery is paid (the Market price)
FOREMAN = 1.5


def all_() -> list[dict]:
    return json.loads(world_state.get("build_contracts") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("build_contracts", json.dumps(found))


def get(contract_id: int) -> dict | None:
    return next((c for c in all_() if c["id"] == contract_id), None)


def active() -> list[dict]:
    return [c for c in all_() if c["status"] != "done"]


def put(contract: dict) -> None:
    _save([contract if c["id"] == contract["id"] else c for c in all_()])


def check(kind: str) -> tuple[kinds.Cost, bool]:
    """What building ``kind`` costs, and whether it is a rebuild. Raises ``Refused``. (Dipping
    into the Treasury's reserve is warned about when it is proposed: reserve_warning.)"""
    maps, village = get_map_manager(), get_village_manager()
    cost = kinds.cost_of(kind)
    if cost is None:
        raise Refused(f"The village cannot build a {kind.replace('_', ' ')}.")
    if not place_add.can_change():
        raise Refused("This island's map cannot change (an old save): nothing new can be built.")
    rebuild = kind != kinds.HOME and maps.exists(kind)
    if rebuild and not village.destroyed(kind):
        raise Refused(f"{maps.place(kind).name.capitalize()} already stands. Only a destroyed "
                      "place can be rebuilt.")  # fmt: skip
    if any(c["kind"] == kind for c in active()) and kind != kinds.HOME:
        raise Refused("That is already being built.")
    cost = cost.half() if rebuild else cost
    if get_economy_manager().treasury() < cost.budget:
        raise Refused(f"The Treasury cannot pay the €{cost.budget} it costs.")
    return cost, rebuild


def open_(kind: str, foreman: str | None, wage: int, round_no: int,
          site: dict | None = None) -> dict:  # fmt: skip
    """A passed proposal: set the budget aside and open the contract. `site`: the one
    site the Overseer chose on the map, instead of the three the server finds."""
    cost, rebuild = check(kind)
    get_economy_manager().treasury_add(-cost.budget)
    found = all_()
    contract = {
        "id": max((c["id"] for c in found), default=0) + 1, "kind": kind, "foreman": foreman,
        "wage": max(int(wage or 0), 14), "budget": cost.budget, "rebuild": rebuild,
        "status": "building" if rebuild else "site", "site": kind if rebuild else None,
        "sites": [] if rebuild else [site] if site else sites.find(cost.w, cost.h),
        "need": {"construction_material": cost.material, "parts": cost.parts,
                 "hours": cost.hours},
        "have": {"construction_material": 0, "parts": 0, "hours": 0.0}, "opened": round_no,
    }  # fmt: skip
    if not rebuild and not contract["sites"]:
        get_economy_manager().treasury_add(cost.budget)
        raise Refused("There is no free land big enough for it on the island.")
    _save([*found, contract])
    what = "rebuild" if rebuild else "build"
    events.append(round_no, "contract_opened", actor="clerk", place="town_hall",
                  text=f"The village will {what} {_name(kind)}: €{cost.budget} is set aside. "
                  f"Builders earn €{contract['wage']} a day.",
                  data={"reach": "village", "contract": contract["id"]})  # fmt: skip
    return contract


def _name(kind: str) -> str:
    if kind == kinds.HOME:
        return "a new house"
    found = kinds.known().get(kind)
    return found["name"] if found else kind.replace("_", " ")


def choose_site(contract_id: int, number: int, slug: str | None, round_no: int) -> dict:
    contract = get(contract_id)
    if contract is None or contract["status"] != "site":
        raise Refused(f"Contract #{contract_id} is not waiting for a site.")
    if contract["foreman"] and slug and slug != contract["foreman"]:
        raise Refused(f"Only the foreman, {agents.name_of(contract['foreman'])}, picks the site.")
    if not 1 <= number <= len(contract["sites"]):
        raise Refused(f"Pick a site from 1 to {len(contract['sites'])}.")
    site = contract["sites"][number - 1]
    if not sites.free(site):  # another site took this land after it was offered
        contract["sites"] = sites.find(site["w"], site["h"])
        put(contract)
        raise Refused("Another building site has taken that land. Check the contracts again "
                      "for the free sites now.")  # fmt: skip
    key = f"site_{contract['id']}"
    place_add.add_place(key, site["x"], site["y"], site["w"], site["h"])
    contract.update(status="building", site=key, chosen=site)
    put(contract)
    site_names.apply(active())
    events.append(round_no, "site_chosen", actor=slug or "clerk", place=key,
                  text=f"The site of {_name(contract['kind'])} is chosen: {site['name']}.",
                  data={"reach": "village", "contract": contract_id})  # fmt: skip
    return contract


def progress(contract: dict) -> float:
    return min(1.0, contract["have"]["hours"] / max(1, contract["need"]["hours"]))


def _supplied(contract: dict) -> float:
    return min(contract["have"][k] / max(1, contract["need"][k])
               for k in ("construction_material", "parts"))  # fmt: skip


def deliver(contract: dict, slug: str, kind: str, count: int) -> int:
    """Take up to ``count`` of ``kind`` for the site and pay for them. Returns how many."""
    room = contract["need"][kind] - contract["have"][kind]
    count = max(0, min(count, room, contract["budget"] // PRICES[kind]))
    if count:
        pay = count * PRICES[kind]
        contract["budget"] -= pay
        contract["have"][kind] += count
        get_economy_manager().earn(slug, pay)
        put(contract)
    return count


def work_hour(contract: dict, slug: str, round_no: int) -> str:
    """One hour of building. Returns a line for the worker."""
    if progress(contract) >= _supplied(contract):
        raise Refused("Work has stopped: the site needs more construction material and parts.")
    step = FOREMAN if slug == contract["foreman"] else 1.0
    contract["have"]["hours"] = min(contract["need"]["hours"], contract["have"]["hours"] + step)
    pay = min(contract["budget"], max(1, round(contract["wage"] / 8)))
    contract["budget"] -= pay
    if pay:
        get_economy_manager().earn(slug, pay)
    put(contract)
    if progress(contract) >= 1.0:
        return finish(contract, round_no)
    return f"You work on the site (€{pay}). It is {round(progress(contract) * 100)}% built."


def finish(contract: dict, round_no: int) -> str:
    village, kind = get_village_manager(), contract["kind"]
    if contract["rebuild"]:
        key = kind
    elif kind == kinds.HOME:
        place_add.remove_place(contract["site"])
        site = contract["chosen"]
        key = place_add.add_home(site["x"], site["y"])
    else:
        place_add.remove_place(contract["site"])
        site = contract["chosen"]
        place_add.add_place(kind, site["x"], site["y"], site["w"], site["h"])
        key = kind
    village.set_condition(key, 100)
    get_disaster_manager().clear_burnt(key)
    if contract["budget"]:
        get_economy_manager().treasury_add(contract["budget"])
    contract.update(status="done", budget=0, place=key, done=round_no)
    put(contract)
    site_names.apply(active())  # the map was laid out again: the other sites keep their names
    name = get_map_manager().place(key).name
    events.append(round_no, "place_built", actor="clerk", place=key,
                  text=f"{name.capitalize()} is finished and open!",
                  data={"reach": "village", "contract": contract["id"]})  # fmt: skip
    return f"That was the last of it: {name} is finished!"
