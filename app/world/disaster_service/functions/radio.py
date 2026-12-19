"""The Radio Station (doc 35 section 2b): order goods by radio for the next boat, and
talk to the other island (plan 39). An order costs the wholesale price plus a radio fee of 20%,
paid by the villager; it is handed to them when the boat docks at 06:00.

State: ``world_state["radio_orders"]`` [{slug, item, count, round}].
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, items, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.neighbour_service import get_neighbour_manager
from app.world.village_service import get_village_manager

__all__ = ["FEE", "TOOLS", "deliver", "orders", "radio_contact", "radio_order"]

FEE = 1.2
_NOT_BY_RADIO = frozenset({"bucket_of_water", "painting", "gift_box"})
_HERE = frozenset({"radio_station"})


def orders() -> list[dict]:
    return json.loads(world_state.get("radio_orders") or "[]")


async def radio_order(ctx: RunContext[TurnRun], item: str, count: int) -> str:
    """Order goods from the Mainland by radio. They come on the next boat (06:00) and are handed
    to you there. You pay now: the wholesale price plus a 20% radio fee.

    Args:
        item: What (anything the Mainland sells: tea, medicine, parts, construction material ...).
        count: How many (1 to 10).
    """
    run = ctx.deps
    kind = get_item_manager().known(item)
    if kind is None or kind in _NOT_BY_RADIO:
        raise Refused(f"The Mainland does not send {item} by order.")
    count = max(1, min(10, int(count)))
    price = round(get_item_manager().wholesale_price(kind) * FEE) * count
    get_economy_manager().pay(run.slug, "mainland", price, f"A radio order of {kind}")
    found = orders()
    found.append({"slug": run.slug, "item": kind, "count": count, "round": run.round})
    world_state.set_value("radio_orders", json.dumps(found))
    events.record(run, "radio_order", f"{agents.name_of(run.slug).split()[0]} ordered {count} "
                  f"{kind.replace('_', ' ')} by radio.", data={"price": price})  # fmt: skip
    return f"Ordered: {count} {kind.replace('_', ' ')} for €{price}. It comes on the next boat."


async def radio_contact(ctx: RunContext[TurnRun], message: str) -> str:
    """Talk to the other island by radio: how they are, and what they think of us.

    Args:
        message: What you say.
    """
    return get_neighbour_manager().contact(ctx.deps, message)


def deliver(round_no: int) -> int:
    """When the boat is in: hand every order to whoever placed it. Returns how many."""
    found = orders()
    if not found or not get_village_manager().boat_docked():
        return 0
    for order in found:
        for _ in range(order["count"]):
            items.add(order["item"], order["slug"])
        events.append(round_no, "radio_order_arrived", actor="boat", target=order["slug"],
                      place="port", public=False,
                      text=f"Your radio order came on the boat: {order['count']} "
                      f"{order['item'].replace('_', ' ')}.")  # fmt: skip
    world_state.set_value("radio_orders", "[]")
    return len(found)


TOOLS = (
    ToolDef(radio_order, tier="place", places=_HERE, minutes=10),
    ToolDef(radio_contact, tier="place", places=_HERE, minutes=10),
)
