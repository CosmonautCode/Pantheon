"""Building contracts (doc 35 section 2). Only the government builds: a passed ``construction``
proposal opens a contract, and the Treasury moves its budget to the public works account.

1. Site: the server offers up to three free sites; the foreman picks one. A building site (a
   real place, ``site_<n>``) appears on the map. A rebuild uses the destroyed place itself.
2. Materials: anyone delivers construction material and parts, paid the Market price from the
   budget. Material in the Government Hall's store goes to the site when the contract opens.
   Work cannot get ahead of the materials delivered.
3. Work: each hour worked counts one hour (the foreman's one and a half), paid from the budget
   at the builders' or the foreman's wage.
4. Done or cancelled: ``payments``. What is left of the budget goes back to the Treasury.

The budget is the materials and the work at those wages (``kinds.budget``), so it pays for
everything and no money leaves the island's accounts (the user's rule of 2026-12-23).

State: ``world_state["build_contracts"]`` [contract]. A contract is a plain dict (see ``open_``).
"""

from __future__ import annotations

import json

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import events, world_state
from app.world.construction_service.functions import kinds, place_add, site_names, sites
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "MATERIALS", "active", "all_", "check", "choose_site", "get", "name", "open_", "progress",
    "put", "stored", "supplied",
]  # fmt: skip

MATERIALS = ("construction_material", "parts")
_ENDED = ("done", "cancelled")


def all_() -> list[dict]:
    return json.loads(world_state.get("build_contracts") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("build_contracts", json.dumps(found))


def get(contract_id: int) -> dict | None:
    return next((c for c in all_() if c["id"] == contract_id), None)


def active() -> list[dict]:
    return [c for c in all_() if c["status"] not in _ENDED]


def put(contract: dict) -> None:
    _save([contract if c["id"] == contract["id"] else c for c in all_()])


def stored() -> dict[str, int]:
    """The construction material and parts in the Government Hall's store."""
    items = get_item_manager()
    return {k: items.hall_count(k) for k in MATERIALS}


def check(kind: str, wage: int = kinds.MIN_WAGE,
          foreman: int | None = None) -> tuple[kinds.Cost, bool, int]:  # fmt: skip
    """What building ``kind`` costs, whether it is a rebuild, and its budget at these daily
    wages. Raises ``Refused``. (Dipping into the reserve is warned about: reserve_warning.)"""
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
    wage = max(kinds.MIN_WAGE, int(wage or 0))
    budget = kinds.budget(cost, wage, kinds.foreman_wage(wage, foreman), stored())
    if get_economy_manager().treasury() < budget:
        raise Refused(f"The Treasury cannot pay the €{budget} it costs.")
    return cost, rebuild, budget


def open_(kind: str, foreman: str | None, wage: int, round_no: int, site: dict | None = None,
          foreman_wage: int | None = None) -> dict:  # fmt: skip
    """A passed proposal: move the budget to the public works account and open the contract.
    ``site``: the one site the Overseer chose on the map, instead of the three the server
    finds."""
    cost, rebuild, budget = check(kind, wage, foreman_wage)
    wage = max(kinds.MIN_WAGE, int(wage or 0))
    found = all_()
    contract = {
        "id": max((c["id"] for c in found), default=0) + 1, "kind": kind, "foreman": foreman,
        "wage": wage, "foreman_wage": kinds.foreman_wage(wage, foreman_wage), "budget": budget,
        "total": budget, "spent": {"materials": 0, "builders": 0, "foreman": 0},
        "rebuild": rebuild, "status": "building" if rebuild else "site",
        "site": kind if rebuild else None,
        "sites": [] if rebuild else [site] if site else sites.find(cost.w, cost.h),
        "need": {"construction_material": cost.material, "parts": cost.parts,
                 "hours": cost.hours},
        "have": {"construction_material": 0, "parts": 0, "hours": 0.0}, "opened": round_no,
    }  # fmt: skip
    if not rebuild and not contract["sites"]:
        raise Refused("There is no free land big enough for it on the island.")
    economy = get_economy_manager()
    economy.pay("treasury", "works", budget, f"Public works: {_name(kind)}")
    for k in MATERIALS:  # what the Government Hall keeps goes to the site first
        contract["have"][k] = get_item_manager().hall_take(k, contract["need"][k])
    _save([*found, contract])
    what = "rebuild" if rebuild else "build"
    events.append(round_no, "contract_opened", actor="clerk", place="town_hall",
                  text=f"The village will {what} {_name(kind)}: €{budget} goes to public works. "
                  f"Builders earn €{wage} a day, the foreman €{contract['foreman_wage']}.",
                  data={"reach": "village", "contract": contract["id"]})  # fmt: skip
    return contract


def _name(kind: str) -> str:
    if kind == kinds.HOME:
        return "a new house"
    found = kinds.known().get(kind)
    return found["name"] if found else kind.replace("_", " ")


def name(contract: dict) -> str:
    return _name(contract["kind"])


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


def supplied(contract: dict) -> float:
    return min(contract["have"][k] / max(1, contract["need"][k]) for k in MATERIALS)
