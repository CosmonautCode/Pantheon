"""Inspect and repair the place you are at (point 24): the condition is real and shared."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["TOOLS", "inspect_place", "repair_place"]


def _here(run: TurnRun):
    place = get_map_manager().place(run.place)
    if place is None or place.kind == "home":
        raise Refused("Look at a public place, not a home.")
    return place


async def inspect_place(ctx: RunContext[TurnRun]) -> str:
    """Look closely at the condition of the place you are at (good, worn, damaged or broken)."""
    place = _here(ctx.deps)
    return get_village_manager().describe_condition(place.key, place.name)


async def repair_place(ctx: RunContext[TurnRun]) -> str:
    """Repair the place you are at with 1 part you carry (more with Crafting skill)."""
    run = ctx.deps
    place = _here(run)
    village = get_village_manager()
    if village.condition(place.key) >= 100:
        raise Refused(f"{place.name.capitalize()} needs no repair.")
    item_id = items.take_one(run.slug, "parts")
    if item_id is None:
        raise Refused("You need parts to repair anything (the Workshop, Market or boat has them).")
    items.move(item_id, None, "gone")
    me = bodies.get(run.slug)
    gain = 20 + 5 * (me.skill("crafting") if me else 0)
    value = village.change_condition(place.key, gain)
    events.record(run, "repaired", f"{me.first_name if me else run.slug} repaired {place.name}.",
                  data={"condition": value, "public_record": True})  # fmt: skip
    return f"You repair {place.name}. " + village.describe_condition(place.key, place.name)


TOOLS = (
    ToolDef(inspect_place, minutes=5, kinds=ANY_TURN),
    ToolDef(repair_place, minutes=40),
)
