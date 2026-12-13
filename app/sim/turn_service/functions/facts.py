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
from app.world.village_service import get_village_manager

__all__ = ["FOOD_PLACES", "facts"]

FOOD_PLACES = {"cafe": "a hot meal", "market": "bread, apples and fish", "tavern": "a drink"}


def _place_line(me: Body) -> str | None:
    economy, village = get_economy_manager(), get_village_manager()
    if me.place == "market":
        stock = village.market_stock()
        prices = {i["kind"]: i["price"] for i in get_item_manager().catalogue()}

        def cost(k: str) -> int:
            return economy.shop_price("market", k, village.price(k, prices.get(k, 1)))

        listed = ", ".join(
            f"{k} {n} left at about €{cost(k)}"
            for k, n in sorted(stock.items())
            if n and k in prices
        )
        return f"The Market stalls really hold: {listed or 'nothing'}."
    if me.place == "cafe":
        meal = economy.shop_price("cafe", "meal", village.price("meal", economy.rules()["meal"]))
        cook = economy.shop_owner("cafe")
        shelf = get_item_manager().place_stock("cafe") if cook else {}
        menu = ", ".join(f"{n} {k}" for k, n in sorted(shelf.items())) or "nothing: no meals"
        if cook == me.slug:
            return (
                f"You run the Kettle. Its shelf holds {menu}. The shelf is not in your hands: "
                "you cannot offer or give it. Customers buy a meal from it themselves with "
                f"buy_meal (€{meal}, paid to you). To feed someone yourself, use buy_meal with "
                "for_villager: free for you, it uses your stock. Fill the shelf with stock_shelf "
                "or cook."
            )
        return (
            f"The Kettle serves a hot meal (stew or soup when made, else a plate) for "
            f"€{meal} until 20:00: use buy_meal. Its shelf holds {menu}."
        )
    if me.place == "bank":
        bank = economy.bank_view()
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
        f"You carry €{me.credits}, have €{saved} saved and owe the Bank €{owed}. Your standing "
        f"in the village is {standing} of 100.",
    ]
    place = _place_line(me)
    if place:
        lines.append(place)
    if me.fullness < 30 and me.place in FOOD_PLACES:
        lines.append(f"You are hungry and you can buy {FOOD_PLACES[me.place]} here now: do it.")
    kinds = sorted(i["kind"].replace("_", " ") for i in get_item_manager().catalogue())
    lines.append(f"Things that exist on the island: {', '.join(kinds)}. Nothing else does: "
                 "there is no copper, solder, seals, timber, nails or tools.")  # fmt: skip
    return "\n".join(lines)
