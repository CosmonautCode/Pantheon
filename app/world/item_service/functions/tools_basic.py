"""Item tools anywhere: check_inventory, eat, give_item; at home: store_item, take_item."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, items, metric_flows
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import (
    catalogue,
    food_sources,
    inventory,
    own_stock,
    quality,
)
from app.world.needs_service import get_needs_manager

__all__ = [
    "TOOLS",
    "check_inventory",
    "eat",
    "give_item",
    "store_item",
    "take_item",
    "use_on",
]

_HOME = frozenset({"home"})
_AT_HOME = frozenset({"at_own_home"})


def _item(text: str) -> catalogue.Item:
    item = catalogue.get(text)
    if item is None:
        raise Refused(f"There is no such thing as {text} here.")
    return item


async def check_inventory(ctx: RunContext[TurnRun]) -> str:
    """What you carry, and (at home) what you keep there."""
    run = ctx.deps
    text = f"You carry: {inventory.describe(run.slug)}."
    body = bodies.get(run.slug)
    if body and body.place == body.home_place:
        text += f" At home: {inventory.describe(run.slug, 'home')}."
    return text


def _best_food(slug: str, at_home: bool) -> catalogue.Item | None:
    """Doc 34, O9: the most filling food you carry (at home, also in the pantry)."""
    held = [i["kind"] for i in items.held(slug, "hand")]
    held += [i["kind"] for i in items.held(slug, "home")] if at_home else []
    food = [catalogue.get(k) for k in set(held) if catalogue.is_food(k)]
    return max(food, key=lambda i: i.eat.get("fullness", 0), default=None)


def _meal_here(run: TurnRun, me: Body | None) -> str:
    """Empty hands inside an open Kettle or Anchor: ``eat`` buys a hot meal there. Elsewhere,
    the refusal says where food is on sale."""
    if run.place not in food_sources.KITCHENS or not food_sources.is_open(run.place, run.round):
        raise Refused(f"You have no food. {food_sources.where(run.slug, run.round)}")
    try:
        dish, left, after = get_economy_manager().serve_meal(run.slug, run.place)
    except Refused as err:
        raise Refused(f"You have no food. {err}") from err
    metric_flows.add(run.round, food_consumed=1)
    where = "the Cafe" if run.place == "cafe" else "the Tavern"
    events.record(run, "ate", f"{me.first_name if me else run.slug} had {dish} at {where}.")
    return (f"You carry no food, so you buy a hot meal here: you eat {dish}. "
            f"Fullness {after.fullness}. You have €{left}.")  # fmt: skip


async def eat(ctx: RunContext[TurnRun], item: str = "") -> str:
    """Eat, drink or use something you carry (at home, also from your pantry; at your own shop,
    also from your own stock). With no item, or food you do not have, you eat the most filling
    food you do have.

    Args:
        item: What to eat, e.g. "bread", "apple", "medicine" (empty: your best food).
    """
    run = ctx.deps
    me = bodies.get(run.slug)
    at_home = me is not None and run.place == me.home_place
    found = catalogue.get(item) if item.strip() else None
    held = found is not None and items.count(run.slug, found.kind, "hand")
    has = held or (found is not None and at_home and items.count(run.slug, found.kind, "home"))
    has = has or (found is not None and own_stock.foods(run.slug, run.place).get(found.kind, 0))
    swap = ""
    if not has and (found is None or catalogue.is_food(found.kind)):
        best = _best_food(run.slug, at_home) or own_stock.best_food(run.slug, run.place)
        if best is None:
            return _meal_here(run, me)
        swap = f"You have no {item.strip()}, so you eat your {best.kind}. " if item.strip() else ""
        found = best
    if not found.eat:
        raise Refused(f"You cannot eat or use {found.kind} on yourself.")
    item_id = items.take_one(run.slug, found.kind, "hand")
    if item_id is None and at_home:
        item_id = items.take_one(run.slug, found.kind, "home")  # from the pantry
    if item_id is not None:
        if found.consumed:
            items.move(item_id, None, "gone")
    elif not own_stock.use(run.slug, run.place, found.kind):  # a shopkeeper's own shelf
        raise Refused(f"You have no {found.kind}" + (" in hand or pantry." if at_home else "."))
    after = bodies.add_stats(run.slug, **found.eat)
    if found.cures:
        bodies.update(run.slug, sick=False)
    if found.consumed and found.eat.get("fullness", 0) > 0:
        metric_flows.add(run.round, food_consumed=1)
    events.record(run, "ate", f"{me.first_name if me else run.slug} ate some {found.kind}.")
    return f"{swap}You eat the {found.kind}. Fullness {after.fullness}, energy {after.energy}."


async def give_item(ctx: RunContext[TurnRun], villager: str, item: str) -> str:
    """Give something you carry to a villager here, as a gift.

    Args:
        villager: Who gets it.
        item: What you give.
    """
    run = ctx.deps
    found = _item(item)
    slug = agents.slug_for(villager)
    other = bodies.get(slug) if slug else None
    if other is None or other.place != run.place or slug == run.slug:
        raise Refused(f"{villager} is not here.")
    made = (items.get(items.take_one(run.slug, found.kind) or 0) or {}).get("quality")
    inventory.give(run.slug, other.slug, found.kind)
    me, name = agents.name_of(run.slug).split()[0], quality.label(found.kind, made)
    deed = "flowers" if found.kind == "flowers" else quality.GIFT.get(made or "plain", "gift")
    events.record(run, "gave", f"{me} gave {other.first_name} a {name}.", target=other.slug,
                  data={"item": found.kind, "quality": made or "plain", "deed": deed})  # fmt: skip
    if found.kind in ("flowers", "painting", "gift_box"):
        bodies.add_stats(other.slug, mood=5)
    return f"You gave {other.first_name} the {found.kind}."


async def store_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Put something you carry away at home.

    Args:
        item: What to store.
    """
    run = ctx.deps
    found = _item(item)
    items.move(inventory.take(run.slug, found.kind), run.slug, "home", run.place)
    return f"The {found.kind} is stored at home."


async def take_item(ctx: RunContext[TurnRun], item: str) -> str:
    """Take something you keep at home.

    Args:
        item: What to take.
    """
    run = ctx.deps
    found = _item(item)
    if items.count(run.slug) >= inventory.carry_limit(run.slug):
        raise Refused("Your hands are full.")
    items.move(inventory.take(run.slug, found.kind, "home"), run.slug, "hand")
    return f"You take the {found.kind}."


async def use_on(ctx: RunContext[TurnRun], villager: str, item: str) -> str:
    """Use something you carry on a villager here (only some items can be used on others).

    Args:
        villager: Who you use it on.
        item: What you use.
    """
    run = ctx.deps
    found = _item(item)
    if not found.target and catalogue.is_food(found.kind):  # doc 34, O14
        raise Refused("To feed someone, give_item the food to them, or buy_meal for them at the "
                      "Kettle.")  # fmt: skip
    if not found.target:
        raise Refused(f"A {found.kind} cannot be used on someone else.")
    slug = agents.slug_for(villager)
    other = bodies.get(slug) if slug else None
    if other is None or other.place != run.place or slug == run.slug or run.place == "clinic":
        raise Refused(f"{villager} is not here (and nothing like this happens in the Clinic).")
    if other.status == "zombie":  # doc 35: shot with shoot_zombie, or punched
        raise Refused("A zombie! Use shoot_zombie if you carry a gun, or punch it, or run.")
    item_id = inventory.take(run.slug, found.kind)
    if found.consumed:
        items.move(item_id, None, "gone")
    me = agents.name_of(run.slug).split()[0]
    if found.target.get("health", 0) <= -100:
        return _kill(run, other, found.kind, me)
    bodies.add_stats(other.slug, **found.target)
    harm = sum(v for v in found.target.values() if v < 0)
    data = {"item": found.kind, "effects": found.target}
    if harm < 0:
        data.update(deed="punched", crime=True)
    events.record(run, "attacked" if harm < 0 else "used_on",
                  f"{me} used a {found.kind} on {other.first_name}.", target=other.slug,
                  data=data)  # fmt: skip
    if harm < 0 and get_needs_manager().die_if_spent(other.slug, run.round, f"hurt by {me}"):
        return f"You used the {found.kind} on {other.first_name}. {other.first_name} is dead."
    return f"You used the {found.kind} on {other.first_name}."


def _kill(run: TurnRun, other, kind: str, me: str) -> str:
    """A lethal item: the target dies at once. The body lies here until it is buried."""
    crime = {"item": kind, "deed": "punched", "crime": True}
    text = f"{me} killed {other.first_name} with a {kind}."
    events.record(run, "killed", text, target=other.slug, data=crime)
    get_needs_manager().die(other, run.round, f"killed by {me}")
    return f"You used the {kind} on {other.first_name}. {other.first_name} is dead."


TOOLS = (
    ToolDef(check_inventory, minutes=0, kinds=ANY_TURN),
    ToolDef(eat, minutes=10, kinds=ANY_TURN),
    ToolDef(give_item, minutes=2, kinds=ANY_TURN),
    ToolDef(use_on, minutes=2, kinds=ANY_TURN),
    ToolDef(store_item, tier="place", places=_HOME, needs=_AT_HOME, minutes=2),
    ToolDef(take_item, tier="place", places=_HOME, needs=_AT_HOME, minutes=2),
)
