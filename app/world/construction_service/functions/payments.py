"""Where a building contract's money goes (the user's rule of 2026-12-23). Every euro of the
budget is in the public works account until it is paid: to whoever delivers materials, to the
builders and the foreman for their hours, and what is left back to the Treasury when the place is
finished or the project is cancelled. Nothing is lost on the way, so the money supply adds up.

A cancelled project gives the Treasury its unspent budget back, and the materials not yet worked
into the building go to the Government Hall's store for the next one."""

from __future__ import annotations

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import events
from app.world.construction_service.functions import contracts, kinds, place_add, site_names
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["cancel", "deliver", "finish", "work_hour"]


def _pay(contract: dict, slug: str, amount: int, what: str) -> int:
    """Pay ``slug`` from the budget, as much of ``amount`` as is left. Returns what was paid."""
    amount = max(0, min(amount, contract["budget"]))
    if amount:
        get_economy_manager().pay("works", slug, amount, f"Public works: {what}")
        contract["budget"] -= amount
        spent = contract.setdefault("spent", {"materials": 0, "builders": 0, "foreman": 0})
        spent[what] = spent.get(what, 0) + amount
    return amount


def _foreman_wage(contract: dict) -> int:
    return contract.get("foreman_wage") or kinds.foreman_wage(contract["wage"])


def deliver(contract: dict, slug: str, kind: str, count: int) -> int:
    """Take up to ``count`` of ``kind`` for the site and pay for them. Returns how many."""
    room = contract["need"][kind] - contract["have"][kind]
    count = max(0, min(count, room, contract["budget"] // kinds.PRICES[kind]))
    if count:
        _pay(contract, slug, count * kinds.PRICES[kind], "materials")
        contract["have"][kind] += count
        contracts.put(contract)
    return count


def work_hour(contract: dict, slug: str, round_no: int) -> str:
    """One hour of building. Returns a line for the worker."""
    if contracts.progress(contract) >= contracts.supplied(contract):
        raise Refused("Work has stopped: the site needs more construction material and parts.")
    boss = slug == contract["foreman"]
    step = kinds.FOREMAN if boss else 1.0
    contract["have"]["hours"] = min(contract["need"]["hours"], contract["have"]["hours"] + step)
    wage = _foreman_wage(contract) if boss else contract["wage"]
    pay = _pay(contract, slug, kinds.hourly(wage), "foreman" if boss else "builders")
    contracts.put(contract)
    if contracts.progress(contract) >= 1.0:
        return finish(contract, round_no)
    return (f"You work on the site (€{pay}). It is {round(contracts.progress(contract) * 100)}% "
            "built.")  # fmt: skip


def _refund(contract: dict) -> int:
    left = contract["budget"]
    if left:
        get_economy_manager().pay("works", "treasury", left, "Public works: unspent budget")
    contract["budget"] = 0
    return left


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
    returned = _refund(contract)
    contract.update(status="done", place=key, done=round_no, returned=returned)
    contracts.put(contract)
    site_names.apply(contracts.active())  # the map was laid out again: other sites keep names
    name = get_map_manager().place(key).name
    events.append(round_no, "place_built", actor="clerk", place=key,
                  text=f"{name.capitalize()} is finished and open!",
                  data={"reach": "village", "contract": contract["id"]})  # fmt: skip
    return f"That was the last of it: {name} is finished!"


def cancel(contract_id: int, round_no: int, by: str | None, why: str = "") -> str:
    """End a project before it is built. Returns a line for whoever cancelled it."""
    contract = contracts.get(contract_id)
    if contract is None or contract["status"] in ("done", "cancelled"):
        raise Refused(f"There is no building project #{contract_id} under way.")
    done = contracts.progress(contract)
    kept = {k: max(0, contract["have"][k] - int(contract["need"][k] * done))
            for k in contracts.MATERIALS}  # fmt: skip
    for k, n in kept.items():
        get_item_manager().hall_put(k, n)
    if contract["status"] == "building" and not contract["rebuild"]:
        place_add.remove_place(contract["site"])
    returned = _refund(contract)
    contract.update(status="cancelled", done=round_no, returned=returned, kept=kept)
    contracts.put(contract)
    site_names.apply(contracts.active())
    name = contracts.name(contract)
    store = f" {kept['construction_material']} construction material and {kept['parts']} parts " \
        "go to the Government Hall's store." if any(kept.values()) else ""  # fmt: skip
    events.append(round_no, "contract_cancelled", actor=by or "clerk", place="town_hall",
                  text=f"The building of {name} is cancelled{': ' + why if why else ''}. "
                  f"€{returned} goes back to the Treasury.{store}",
                  data={"reach": "village", "contract": contract_id})  # fmt: skip
    return f"Project #{contract_id} is cancelled. €{returned} is back in the Treasury.{store}"
