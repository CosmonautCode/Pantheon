"""Inspect and repair the place you are at (point 24): the condition is real and shared."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["TOOLS", "clear_weeds", "flags", "inspect_place", "repair_place"]

WEEDS_PAY = 2  # doc 35: the Treasury pays a little for clearing a place


def _here(run: TurnRun):
    place = get_map_manager().place(run.place)
    if place is None:
        raise Refused("There is nothing here to look at.")
    return place


async def inspect_place(ctx: RunContext[TurnRun]) -> str:
    """Look closely at the condition of the place you are at (fine, worn, damaged, unsafe, a
    ruin or destroyed)."""
    place = _here(ctx.deps)
    return get_village_manager().describe_condition(place.key, place.name)


async def repair_place(ctx: RunContext[TurnRun]) -> str:
    """Repair the building or house you are at with 1 construction material (best) or 1 part
    you carry. Crafting skill repairs more. The Market and the boat sell construction
    material."""
    run = ctx.deps
    place = _here(run)
    village = get_village_manager()
    if village.condition(place.key) >= 100:
        raise Refused(f"{place.name.capitalize()} needs no repair.")
    if village.destroyed(place.key):  # doc 35: only a rebuild brings it back
        raise Refused(f"{place.name.capitalize()} is destroyed. It cannot be repaired: it must "
                      "be rebuilt (a proposal at the Government Hall).")  # fmt: skip
    used, item_id = "construction_material", items.take_one(run.slug, "construction_material")
    if item_id is None:
        used, item_id = "parts", items.take_one(run.slug, "parts")
    if item_id is None:
        raise Refused("You need construction material (or parts) to repair anything. The "
                      "Market and the supply boat sell construction material.")  # fmt: skip
    items.move(item_id, None, "gone")
    me = bodies.get(run.slug)
    gain = (30 if used == "construction_material" else 20) + 5 * (me.skill("crafting") if me else 0)
    value = village.change_condition(place.key, gain)
    events.record(run, "repaired", f"{me.first_name if me else run.slug} repaired {place.name}.",
                  data={"condition": value, "public_record": True})  # fmt: skip
    paid = get_governance_manager().pay_repair(run.slug, place.key, place.name, run.round)
    return f"You repair {place.name}. " + village.describe_condition(place.key, place.name) + paid


async def clear_weeds(ctx: RunContext[TurnRun]) -> str:
    """Cut back the weeds, vines and grass that have grown over the place you are at. The
    Treasury pays €2 for it."""
    run = ctx.deps
    place = _here(run)
    village = get_village_manager()
    if village.overgrowth(place.key) <= 0:
        raise Refused(f"Nothing has grown over {place.name}.")
    left = village.clear_overgrowth(place.key, 30, run.round)
    if get_economy_manager().treasury() >= WEEDS_PAY:
        get_economy_manager().pay("treasury", run.slug, WEEDS_PAY, "Clearing weeds")
    events.record(run, "cleared_weeds", f"{bodies.get(run.slug).first_name} cleared the weeds at "
                  f"{place.name}.")  # fmt: skip
    return f"You cut it back. Overgrowth at {place.name}: {left}/100."


def flags(run: TurnRun) -> set[str]:
    return {"overgrown"} if get_village_manager().overgrowth(run.place) > 20 else set()


TOOLS = (
    ToolDef(inspect_place, minutes=5, kinds=ANY_TURN),
    ToolDef(repair_place, minutes=40),
    ToolDef(clear_weeds, tier="situational", needs=frozenset({"overgrown"}), minutes=30),
)
