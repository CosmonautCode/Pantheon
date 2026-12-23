"""Grounding (plan 14 E22): the facts a villager can rely on, every turn. The real Treasury,
rates, regime and governor; their own money and standing; what this place really sells; and the
list of things that exist, so nobody invents copper, seals or a €1,240 Treasury."""

from __future__ import annotations

from app.foundation.common_service import agents
from app.foundation.database_service.models import Body
from app.mind.relationship_service import get_relationship_manager
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager
from app.world.item_service import get_item_manager

__all__ = ["facts"]

_KITCHENS = {"cafe": ("The Kettle", 20), "tavern": ("The Anchor", 22)}  # name, closes at


def _kitchen_line(me: Body) -> str:
    """The Kettle or the Anchor: what its shelf really holds, and how a meal is had."""
    economy, goods = get_economy_manager(), get_item_manager()
    name, closes = _KITCHENS[me.place]
    meal, kinds = economy.meal_price(me.place), economy.meal_kinds()
    shelf = {k: n for k, n in goods.place_stock(me.place).items() if k in kinds}
    menu = ", ".join(f"{n} {k}" for k, n in sorted(shelf.items())) or "nothing: no meals"
    bar = ""
    if me.place == "tavern":
        drink = economy.shop_price("tavern", "drink", 3)
        bar = f" Behind the bar: {goods.drinks()} drinks at €{drink} (order_a_round)."
    if economy.shop_owner(me.place) == me.slug:
        return (
            f"You run {name.replace('The', 'the')}. Its shelf holds {menu}. The shelf is not in "
            "your hands: you cannot offer or give it. Customers buy a meal from it themselves "
            f"with buy_meal (€{meal}, paid to you). To feed someone yourself, use buy_meal with "
            "for_villager: free for you, it uses your stock. Fill the shelf with stock_shelf "
            f"or cook.{bar}"
        )
    if not shelf:
        return (f"{name}'s shelf holds nothing: no meals here now, and waiting will not bring "
                f"one.{bar}")  # fmt: skip
    return (
        f"{name} serves a hot meal (stew or soup when made, else a plate) for "
        f"€{meal} until {closes}:00: use buy_meal. Its shelf holds {menu}.{bar}"
    )


def _place_line(me: Body) -> str | None:
    if me.place == "market":
        return get_item_manager().stall_line(me.slug)
    if me.place in _KITCHENS:
        return _kitchen_line(me)
    if me.place == "bank":
        bank = get_economy_manager().bank_view()
        return f"The Bank's reserve is €{bank['reserve']}; it can lend €{bank['lendable']} now."
    return None


def facts(me: Body) -> str:
    economy, n = get_economy_manager(), get_governance_manager().nation()
    rules = economy.rules()
    saved = economy.bank_view()["savings"].get(me.slug, 0)
    owed = sum(x["amount"] - x["repaid"] for x in economy.bank_loans(me.slug))
    governor = n.get("leader")
    standing = get_relationship_manager().standing(me.slug)
    lines = [
        "Facts you can rely on (anything else you hear may be wrong): "
        f"the Treasury holds €{economy.treasury()}; wage tax {n.get('tax_rate', 0)}%; upkeep "
        f"€{rules['upkeep']} a day; customs {rules['import_duty']}% on imports; regime "
        f"{n.get('regime', 'democracy')}; governor "
        f"{agents.name_of(governor) if governor else 'nobody'}. "
        f"You carry €{me.credits} of your own (not the Treasury's), have €{saved} saved and owe "
        f"the Bank €{owed}. Your standing "
        f"in the village is {standing} of 100.",
    ]
    place = _place_line(me)
    if place:
        lines.append(place)
    hungry = get_item_manager().eat_here(me.slug) if me.fullness < 30 else None
    if hungry:
        lines.append(hungry)
    kinds = sorted(i["kind"].replace("_", " ") for i in get_item_manager().catalogue())
    lines.append(f"Things that exist on the island: {', '.join(kinds)}. Nothing else does: "
                 "there is no copper, solder, seals, timber, nails or tools.")  # fmt: skip
    return "\n".join(lines)
