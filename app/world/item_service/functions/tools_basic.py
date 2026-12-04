"""Item tools anywhere: check_inventory, eat, give_item; at home: store_item, take_item."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items
from app.world.item_service.functions import catalogue, inventory

__all__ = ["TOOLS", "check_inventory", "eat", "give_item", "store_item", "take_item"]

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
    """Eat or drink something you carry.

    Args:
        item: What to eat, e.g. "bread", "apple", "medicine".
    """
    run = ctx.deps
    found = _item(item)
    if not found.eat:
        raise Refused(f"You cannot eat {found.kind}.")
    items.move(inventory.take(run.slug, found.kind), None, "gone")
    after = bodies.add_stats(run.slug, **found.eat)
    if found.cures:
        bodies.update(run.slug, sick=False)
    me = bodies.get(run.slug)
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
                  data={"item": found.kind, "deed": "gift"})  # fmt: skip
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
    if items.count(run.slug) >= catalogue.CARRY_LIMIT:
        raise Refused("Your hands are full.")
    items.move(inventory.take(run.slug, found.kind, "home"), run.slug, "hand")
    return f"You take the {found.kind}."


TOOLS = (
    ToolDef(check_inventory, minutes=0, kinds=ANY_TURN),
    ToolDef(eat, minutes=10, kinds=ANY_TURN),
    ToolDef(give_item, minutes=2, kinds=ANY_TURN),
    ToolDef(store_item, tier="place", places=_HOME, needs=_AT_HOME, minutes=2),
    ToolDef(take_item, tier="place", places=_HOME, needs=_AT_HOME, minutes=2),
)
