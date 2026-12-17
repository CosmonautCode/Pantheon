"""Where there is food to buy now, read from the real stock: the Market stall, the Kettle and the
Anchor. Every hunger hint comes from here, so nobody is sent to an empty kitchen, and at the
Market it is plain that food comes from the trader's stall, not from the other shoppers."""

from __future__ import annotations

import re

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, items, world_state
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import catalogue, tools_places
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "KITCHENS", "eat_here", "is_open", "kitchen_food", "stall_food", "stall_hint", "stall_line",
    "stall_text", "where",
]  # fmt: skip

KITCHENS = {"cafe": "the Kettle", "tavern": "the Anchor"}
_ABOUT_FOOD = re.compile(r"\b(food|eat|meals?|hungry|starving|ingredients?)\b")


def is_open(place: str, round_no: int) -> bool:
    maps, village = get_map_manager(), get_village_manager()
    if maps.place(place) is None:
        return False  # this island has no such place
    weather = maps.weather(world_state.get_int("seed", 7), round_no)
    return maps.closed_reason(place, round_no, weather, frozenset(village.closed_now())) is None


def _filling(kind: str) -> int:
    return catalogue.get(kind).eat.get("fullness", 0)


def stall_food(slug: str) -> list[tuple[str, int, int]]:
    """``(kind, price for this villager, how many)`` on the stall, the most filling first."""
    me = bodies.get(slug)
    found = [
        (kind, tools_places.stall_price(catalogue.get(kind), me, False), n)
        for kind, n in get_village_manager().market_stock().items()
        if n > 0 and catalogue.is_food(kind)
    ]
    return sorted(found, key=lambda f: -_filling(f[0]))


def stall_text(slug: str) -> str:
    return ", ".join(f"{kind} €{price} ({n} left)" for kind, price, n in stall_food(slug))


def _stall_name() -> str:
    trader = get_economy_manager().shop_owner("market")
    return f"{agents.name_of(trader).split()[0]}'s stall" if trader else "the stall"


def kitchen_food(place: str) -> int:
    """How many meals the shelf of the Kettle or the Anchor can serve."""
    economy = get_economy_manager()
    owner = economy.shop_owner(place)
    if not owner:
        return 0
    return sum(1 for i in items.held(owner, "shop") if i["kind"] in economy.meal_kinds())


def where(slug: str, round_no: int) -> str:
    """Where this villager can get food now, and whether its cash pays for it."""
    me, economy = bodies.get(slug), get_economy_manager()
    options, prices = [], []
    for place, name in KITCHENS.items():
        meals = kitchen_food(place)
        if economy.shop_owner(place) == slug:
            if meals:
                return f"Your own kitchen has food: buy_meal at {name} is free for you."
        elif meals and is_open(place, round_no):
            prices.append(economy.meal_price(place))
            options.append(f"{name} has {meals} hot meals at €{prices[-1]} (buy_meal there)")
    food = stall_food(slug)
    if food and economy.shop_owner("market") == slug:
        return f"Your own stall has food ({stall_text(slug)}): at the Market, eat it for free."
    if food and is_open("market", round_no):
        prices.append(min(price for _, price, _ in food))
        options.append(f"{_stall_name()} at the Market sells {stall_text(slug)} (go there and "
                       "use buy_item; you need not ask anyone)")  # fmt: skip
    if not options:
        return "No shop is selling food now. Ask someone for food, or try again when they open."
    text = f"Food is on sale now: {'; '.join(options)}."
    if me.credits < min(prices):
        return (f"{text} You have €{me.credits}, too little for any of it: look for paid work, "
                "or ask someone for money or food.")  # fmt: skip
    return f"{text} You have €{me.credits}: buy some now."


def eat_here(slug: str) -> str | None:
    """What a hungry villager can do about it in this very place, or ``None``."""
    me, economy = bodies.get(slug), get_economy_manager()
    if me.place == "market":
        food = stall_food(slug)
        if food and economy.shop_owner("market") == slug:
            return f"You are hungry: eat the {food[0][0]} from your own stall now (eat)."
        best = next((kind for kind, price, _ in food if price <= me.credits), None)
        if best:
            return (f'You are hungry: buy food from the stall now, e.g. buy_item with item '
                    f'"{best}" and eat_now true.')  # fmt: skip
    if me.place in KITCHENS and kitchen_food(me.place):
        if economy.shop_owner(me.place) == slug or economy.meal_price(me.place) <= me.credits:
            return "You are hungry and there is a hot meal here: use buy_meal now."
    return None


def stall_line(slug: str) -> str:
    """The Market, for someone standing in it: who sells, what, and how to buy."""
    me, stock = bodies.get(slug), get_village_manager().market_stock()
    listed = ", ".join(
        f"{kind} {n} left at €{tools_places.stall_price(catalogue.get(kind), me, False)}"
        for kind, n in sorted(stock.items())
        if n and catalogue.get(kind)
    ) or "nothing"  # fmt: skip
    if get_economy_manager().shop_owner("market") == slug:
        return (f"You run the Market stall. It really holds: {listed}. The goods are on the stall, "
                "not in your hands. Customers buy from it themselves with buy_item and the money "
                "comes to you. Your own stall is free to you: eat from it, or buy_item to take "
                "goods into your hands.")  # fmt: skip
    return (f"The Market is {_stall_name()}. It really holds: {listed}. Buy from the stall "
            "yourself with buy_item: you need not ask or wait for anyone. The other villagers here "
            "are shoppers like you and do not sell its goods.")  # fmt: skip


def stall_hint(slug: str, text: str) -> str:
    """For a villager at the Market asking about food the stall sells: buy it. Else ""."""
    me = bodies.get(slug)
    if me.place != "market" or get_economy_manager().shop_owner("market") == slug:
        return ""
    food, said = stall_food(slug), text.lower()
    if get_village_manager().market_stock().get("flour") and re.search(r"\bflour\b", said):
        return f" {_stall_name()} here sells flour: use buy_item."
    if not food or not (_ABOUT_FOOD.search(said)
                        or any(re.search(rf"\b{k}s?\b", said) for k, _, _ in food)):  # fmt: skip
        return ""
    return (f" You need not ask: {_stall_name()} here sells {stall_text(slug)}. Buy it yourself "
            "with buy_item.")  # fmt: skip
