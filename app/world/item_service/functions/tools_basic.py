"""Item tools anywhere: check_inventory, eat, give_item; at home: store_item, take_item."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, metric_flows
from app.world.item_service.functions import catalogue, inventory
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


async def eat(ctx: RunContext[TurnRun], item: str) -> str:
    """Eat, drink or use something you carry (at home, also from your pantry).

    Args:
        item: What to eat, e.g. "bread", "apple", "medicine".
    """
    run = ctx.deps
    found = _item(item)
    if not found.eat:
        raise Refused(f"You cannot eat or use {found.kind} on yourself.")
    me = bodies.get(run.slug)
    at_home = me is not None and run.place == me.home_place
    item_id = items.take_one(run.slug, found.kind, "hand")
    if item_id is None and at_home:
        item_id = items.take_one(run.slug, found.kind, "home")  # from the pantry
    if item_id is None:
        raise Refused(f"You have no {found.kind}" + (" in hand or pantry." if at_home else "."))
    if found.consumed:
        items.move(item_id, None, "gone")
    after = bodies.add_stats(run.slug, **found.eat)
    if found.cures:
        bodies.update(run.slug, sick=False)
    if found.consumed and found.eat.get("fullness", 0) > 0:
        metric_flows.add(run.round, food_consumed=1)
    events.record(run, "ate", f"{me.first_name if me else run.slug} ate some {found.kind}.")
    return f"You eat the {found.kind}. Fullness {after.fullness}, energy {after.energy}."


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
    inventory.give(run.slug, other.slug, found.kind)
    me = agents.name_of(run.slug).split()[0]
    events.record(run, "gave", f"{me} gave {other.first_name} a {found.kind}.", target=other.slug,
                  data={"item": found.kind,
                        "deed": "flowers" if found.kind == "flowers" else "gift"})  # fmt: skip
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
    if not found.target:
        raise Refused(f"A {found.kind} cannot be used on someone else.")
    slug = agents.slug_for(villager)
    other = bodies.get(slug) if slug else None
    if other is None or other.place != run.place or slug == run.slug or run.place == "clinic":
        raise Refused(f"{villager} is not here (and nothing like this happens in the Clinic).")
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
