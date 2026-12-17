"""Cooking at home (requests after plan 14): buy ingredients at the Market, cook at home, and
keep food in the pantry for the night, when the shops are shut. Food stored at home can be
eaten at home without carrying it."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import seeded, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    metric_flows,
    world_state,
)
from app.world.economy_service import get_economy_manager

__all__ = ["DISHES", "FOOD", "TOOLS", "cook", "pantry", "todo"]

DISHES = {  # dish: ingredients (taken from your hands or your pantry)
    "bread": {"flour": 1},
    "soup": {"vegetables": 2},
    "stew": {"fish": 1, "vegetables": 1},
}
FOOD = ("bread", "apple", "fish", "stew", "soup", "vegetables")
_KITCHENS = {"cafe": "the Kettle", "tavern": "the Anchor"}  # places with a kitchen at work


def pantry(slug: str) -> dict[str, int]:
    """Food in hand and stored at home."""
    found: dict[str, int] = {}
    for held_in in ("hand", "home"):
        for item in items.held(slug, held_in):
            if item["kind"] in FOOD:
                found[item["kind"]] = found.get(item["kind"], 0) + 1
    return found


def _use(slug: str, kind: str) -> None:
    item_id = (items.take_one(slug, kind, "hand") or items.take_one(slug, kind, "home")
               or items.take_one(slug, kind, "shop"))  # fmt: skip
    if item_id is None:
        raise Refused(f"You have no {kind} in hand or in your pantry.")
    items.move(item_id, None, "gone")


async def cook(ctx: RunContext[TurnRun], dish: str) -> str:
    """Cook at home from ingredients in your hands or pantry: bread (1 flour), soup
    (2 vegetables) or stew (1 fish, 1 vegetables). Cooking skill makes extra portions. The
    keeper of the Kettle or the Anchor cooks at work, onto the shelf.

    Args:
        dish: bread, soup or stew.
    """
    run = ctx.deps
    me = bodies.get(run.slug)
    at_work = run.place in _KITCHENS  # doc 35: the Anchor has a kitchen too
    cook_here = at_work and get_economy_manager().shop_owner(run.place) == run.slug
    if not (run.place == getattr(me, "home_place", None) or cook_here):
        raise Refused("Cook in your own kitchen at home, or at the Kettle or the Anchor if you "
                      "run it.")  # fmt: skip
    dish = dish.strip().lower()
    if dish not in DISHES:
        raise Refused(f"You can cook: {', '.join(DISHES)}.")
    if any(_count(run.slug, k) < n for k, n in DISHES[dish].items()):
        raise Refused(f"For {dish} you need {_list(DISHES[dish])}. Buy them at the Market.")
    for kind, n in DISHES[dish].items():
        for _ in range(n):
            _use(run.slug, kind)
    portions = _portions(me.skill("cooking") if me else 0, run)
    shelf = "shop" if cook_here else "home"  # the cook fills the kitchen's shelf
    for _ in range(portions):
        items.add(dish, run.slug, held_in=shelf)
    metric_flows.add(run.round, food_produced=portions)
    where = _KITCHENS[run.place] if cook_here else "home"
    events.record(run, "cooked", f"{me.first_name if me else run.slug} cooked {dish} at {where}.")
    if shelf == "shop":
        return f"You cook {portions} {dish} and put it on {_KITCHENS[run.place]}'s shelf."
    return f"You cook {portions} {dish} and put it in your pantry. Eat it any time at home."


def _portions(level: int, run: TurnRun) -> int:
    """One, two with Cooking 1, a third half the time with Cooking 2, always with Cooking 3."""
    seed = world_state.get_int("seed", 7)
    lucky = level == 2 and seeded.chance(seed, run.round, 0.5, "cook", run.slug, run.calls_left)
    return min(level, 1) + 1 + (1 if level >= 3 or lucky else 0)


def _count(slug: str, kind: str) -> int:
    return sum(1 for held_in in ("hand", "home", "shop") for i in items.held(slug, held_in)
               if i["kind"] == kind)  # fmt: skip


def _list(needs: dict[str, int]) -> str:
    return ", ".join(f"{n} {k}" for k, n in needs.items())


def todo(slug: str, round_no: int) -> list[str]:
    """Evening: stock the pantry before the Market closes at 22:00."""
    hour = village_time.hour_of(round_no)
    if not 17 <= hour < 22 or sum(pantry(slug).values()) >= 2:
        return []
    return [
        "Your pantry is nearly empty and the shops shut tonight: buy food or ingredients "
        "(flour, vegetables, fish) at the Market before 22:00 and store it at home. The "
        "Kettle stops serving at 20:00; the Anchor serves meals until 22:00."
    ]


TOOLS = (
    ToolDef(cook, tier="place", places=frozenset({"home", "cafe", "tavern"}), minutes=30),
)  # fmt: skip
