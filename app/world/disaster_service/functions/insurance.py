"""Fire insurance at the Bank (doc 35, G13).

A shop owner insures their shop, a villager their house, and the treasurer a public building
(paid from the Treasury). The premium is 2% of the place's rebuild cost a week, taken each
Monday at 07:00; a premium that cannot be paid ends the cover. After a fire the Bank pays the
share of the rebuild cost that the fire burned (a house from 80 to 20: 60% of €150). Arson by
the insured pays nothing and is fraud. The Bank pays from its reserve, as much as it has.

State: ``world_state["insurance"]`` {place: {"holder": slug or "treasury", "since": round}}.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager

__all__ = ["PREMIUM", "TOOLS", "claim", "insure", "on_round", "policies", "rebuild_cost"]

PREMIUM = 0.02
# Rebuild costs by kind (doc 35 section 2's table); the construction step reads them too.
_COSTS = {"home": 150, "radio_station": 350, "watch_house": 350, "fire_station": 450,
          "town_hall": 900, "helipad": 900}  # fmt: skip
_MEDIUM = 600
TREASURY, BANK = "treasury", "bank"


def rebuild_cost(place: str) -> int:
    found = get_map_manager().place(place)
    kind = found.kind if found else place
    return _COSTS.get(kind, _MEDIUM)


def policies() -> dict[str, dict]:
    return json.loads(world_state.get("insurance") or "{}")


def _save(found: dict[str, dict]) -> None:
    world_state.set_value("insurance", json.dumps(found))


def _may_insure(slug: str, place: str) -> str | None:
    """Who pays for ``place``'s cover when ``slug`` asks: themselves, the Treasury, or nobody."""
    body = bodies.get(slug)
    if body and body.home_place == place:
        return slug
    if get_economy_manager().shop_owner(place) == slug:
        return slug
    if town.holder("treasurer") == slug and get_map_manager().place(place):
        return TREASURY
    return None


async def insure(ctx: RunContext[TurnRun], place: str) -> str:
    """Insure a building against fire at the Bank: your house, your own shop, or (as treasurer)
    a public building. 2% of its rebuild cost a week, taken on Mondays.

    Args:
        place: Which building.
    """
    run = ctx.deps
    me = bodies.get(run.slug)
    key = get_map_manager().resolve(place, me.home if me else None)
    if key is None:
        raise Refused(f"There is no {place} on the island.")
    holder = _may_insure(run.slug, key)
    if holder is None:
        raise Refused("You can insure your own house, your own shop, or (as treasurer) a "
                      "public building.")  # fmt: skip
    found = policies()
    if key in found:
        raise Refused("That building is already insured.")
    premium = max(1, round(rebuild_cost(key) * PREMIUM))
    get_economy_manager().pay(holder, BANK, premium, "A fire insurance premium")
    found[key] = {"holder": holder, "since": run.round}
    _save(found)
    name = get_map_manager().place(key).name
    events.record(run, "insured", f"{agents.name_of(run.slug).split()[0]} insured {name} "
                  "against fire.", data={"premium": premium})  # fmt: skip
    return f"{name.capitalize()} is insured. €{premium} now and every Monday."


def on_round(round_no: int) -> None:
    """Monday 07:00: take the week's premiums. A premium that cannot be paid ends the cover."""
    if village_time.hour_of(round_no) != 7 or (village_time.day_of(round_no) - 1) % 7:
        return
    found = policies()
    for place, policy in list(found.items()):
        premium = max(1, round(rebuild_cost(place) * PREMIUM))
        try:
            get_economy_manager().pay(policy["holder"], BANK, premium, "A fire insurance premium")
        except Refused:
            found.pop(place)
            events.append(round_no, "insurance_lapsed", actor="bank", place=place,
                          text=f"The fire cover on {place} lapsed: no premium paid.")  # fmt: skip
    _save(found)


def claim(place: str, before: int, after: int, round_no: int, arsonist: str | None) -> int:
    """Pay out after a fire took ``place`` from ``before`` to ``after``. Returns the payout."""
    policy = policies().get(place)
    if policy is None or after >= before:
        return 0
    if arsonist and arsonist == policy["holder"]:
        events.append(round_no, "fraud", actor=arsonist, place="bank",
                      text=f"{agents.name_of(arsonist)} burned their own insured building. "
                      "The Bank pays nothing.", data={"crime": "fraud"})  # fmt: skip
        return 0
    owed = round(rebuild_cost(place) * (before - after) / 100)
    economy = get_economy_manager()
    paid = min(owed, int(economy.bank_view().get("reserve", owed)))
    if paid > 0:
        economy.pay(BANK, policy["holder"], paid, "A fire insurance claim")
    short = " The Bank could not pay it all." if paid < owed else ""
    events.append(round_no, "insurance_paid", actor="bank", place=place,
                  text=f"The Bank paid €{paid} for the fire at {place}.{short}",
                  data={"reach": "village", "paid": paid, "owed": owed})  # fmt: skip
    return paid


TOOLS = (ToolDef(insure, tier="place", places=frozenset({"bank"}), minutes=10),)
