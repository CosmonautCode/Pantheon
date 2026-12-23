"""Money tools: give_cash, and paying for food, drink and care at the Cafe and Clinic."""

from __future__ import annotations

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    metric_flows,
    world_state,
)
from app.world.economy_service.functions import (
    accounts,
    econ_rules,
    ledger,
    money_laws,
    shop_prices,
)
from app.world.village_service import get_village_manager

__all__ = [
    "FOOD", "TOOLS", "buy_drink", "buy_meal", "get_treatment", "give_cash", "meal_cost_key",
    "meal_price", "serve_meal",
]  # fmt: skip

_CAFE, _CLINIC = frozenset({"cafe"}), frozenset({"clinic"})
_KITCHENS = frozenset({"cafe", "tavern"})  # doc 35: the Anchor serves meals too
_KITCHEN_NAMES = {"cafe": "The Kettle", "tavern": "The Anchor"}


def meal_cost_key(place: str) -> str:
    """Where a kitchen's meal cost is kept (menu_price.py writes it each hour)."""
    return "meal_cost" if place == "cafe" else f"meal_cost_{place}"


def _cost(key: str, place: str = "cafe") -> int:
    if key == "meal":  # doc 34, O10: from what the shelf holds (menu_price.py), else the rule
        base = world_state.get_int(meal_cost_key(place), 0) or econ_rules.get()["meal"]
    else:
        base = defaults.PRICES[key]
    price = get_village_manager().price(key, base)
    found = shop_prices.get(place, key, price) if key in ("meal", "drink") else price
    return money_laws.capped(key, found)  # doc 34: a price cap


def meal_price(place: str) -> int:
    return _cost("meal", place)


FOOD = ("stew", "soup", "bread", "vegetables", "fish", "apple", "flour")  # served in this order


def _owner(place: str) -> str:
    """Who is paid at ``place``: the shopkeeper, else the Treasury (the Clinic is a public
    service: the doctor is paid a salary and fees go to the Treasury)."""
    return shop_prices.owner_of(place) or accounts.TREASURY


def _pay_owner(buyer: str, place: str, amount: int, what: str) -> int:
    owner = _owner(place)
    if owner == buyer:
        return bodies.get(buyer).credits  # eating at your own Cafe costs nothing but stock
    accounts.sale(buyer, owner, amount, what)
    return bodies.get(buyer).credits


def _use_stock(place: str) -> str:
    """A meal comes from the kitchen's own shelf: stew or soup when the cook has made some,
    else a plate cooked from bread, vegetables or fish. Returns what was served."""
    owner = _owner(place)
    for kind in FOOD:
        item_id = items.take_one(owner, kind, "shop") if owner != accounts.TREASURY else None
        if item_id is not None:
            items.move(item_id, None, "gone")
            return {"stew": "a bowl of stew", "soup": "a bowl of soup"}.get(
                kind, f"a hot plate ({kind})"
            )
    raise Refused(f"{_KITCHEN_NAMES[place]}'s kitchen is empty: the cook needs bread, "
                  "vegetables or fish. Do not wait: buy food at the Market.")  # fmt: skip


def serve_meal(buyer: str, place: str, eater: str | None = None) -> tuple[str, int, Body]:
    """Serve one hot meal at a kitchen: the buyer pays, the eater is fed. The money is checked
    before the shelf is used, so a refused meal loses no stock. Returns the dish, the buyer's
    cash left and the eater's body."""
    cost = _cost("meal", place)
    cash = bodies.get(buyer).credits
    if _owner(place) != buyer and cash < cost:
        raise Refused(f"A meal here costs €{cost} and you have €{cash}.")
    dish = _use_stock(place)
    left = _pay_owner(buyer, place, cost, "A meal")
    after = bodies.add_stats(eater or buyer, fullness=40, energy=8, health=2, mood=2,
                             warmth=20)  # fmt: skip
    return dish, left, after


def _name(slug: str) -> str:
    return agents.name_of(slug).split()[0]


async def give_cash(ctx: RunContext[TurnRun], villager: str, amount: int, why: str = "") -> str:
    """Hand cash to a villager here, as a gift or a payment.

    Args:
        villager: Who gets them.
        amount: How much, in euros.
        why: What it is for (optional).
    """
    run = ctx.deps
    slug = agents.slug_for(villager)
    other = bodies.get(slug) if slug else None
    if other is None or other.place != run.place or slug == run.slug:
        raise Refused(f"{villager} is not here.")
    left = ledger.transfer(run.slug, other.slug, amount, "That")
    note = f" for {why.strip()}" if why.strip() else ""
    text = f"{_name(run.slug)} gave €{amount} to {other.first_name}{note}."
    events.record(run, "gave", text, target=other.slug, data={"credits": amount})
    return f"You gave €{amount}. You have {left} left."


async def buy_meal(ctx: RunContext[TurnRun], for_villager: str | None = None) -> str:
    """Buy a hot meal at the Kettle (the Cafe) or the Anchor (the Tavern): stew or soup when
    the cook has made some, else a hot plate. For yourself, or as a treat for someone here.
    This is how you get stew: just buy a meal. The keeper serves from the shelf for free.

    Args:
        for_villager: Optional: who you treat to the meal.
    """
    run = ctx.deps
    eater = run.slug
    if for_villager:
        eater = agents.slug_for(for_villager) or ""
        body = bodies.get(eater)
        if body is None or body.place != run.place or eater == run.slug:
            raise Refused(f"{for_villager} is not here.")
    dish, left, after = serve_meal(run.slug, run.place, eater)
    if eater == run.slug:
        metric_flows.add(run.round, food_consumed=1)
        where = "the Cafe" if run.place == "cafe" else "the Tavern"
        events.record(run, "ate", f"{_name(run.slug)} had {dish} at {where}.")
        return f"You eat {dish}. Fullness {after.fullness}. You have €{left}."
    metric_flows.add(run.round, food_consumed=1)
    events.record(run, "treated", f"{_name(run.slug)} bought {_name(eater)} a meal.",
                  target=eater, data={"deed": "treated_to_food"})  # fmt: skip
    return f"You treat {_name(eater)} to a meal. You have €{left}."


async def buy_drink(ctx: RunContext[TurnRun]) -> str:
    """Buy a drink at the Cafe (€1): a little energy and cheer."""
    run = ctx.deps
    left = _pay_owner(run.slug, "cafe", _cost("drink"), "A drink")
    after = bodies.add_stats(run.slug, energy=5, mood=2)
    events.record(run, "drank", f"{_name(run.slug)} had a drink.")
    return f"Refreshing. Energy {after.energy}. You have €{left}."


async def get_treatment(ctx: RunContext[TurnRun]) -> str:
    """Get treated at the Clinic (€4): health +25, and sickness cured."""
    run = ctx.deps
    left = _pay_owner(run.slug, "clinic", _cost("treatment"), "Treatment")
    after = bodies.add_stats(run.slug, health=25)
    bodies.update(run.slug, sick=False)
    events.record(run, "treated_at_clinic", f"{_name(run.slug)} was treated at the Clinic.")
    return f"You feel better. Health {after.health}. You have €{left}."


TOOLS = (
    ToolDef(give_cash, minutes=2),
    ToolDef(buy_meal, tier="place", places=_KITCHENS, minutes=20, kinds=REGULAR_ONLY),
    ToolDef(buy_drink, tier="place", places=_CAFE, minutes=5),
    ToolDef(get_treatment, tier="place", places=_CLINIC, minutes=20, kinds=REGULAR_ONLY),
)
