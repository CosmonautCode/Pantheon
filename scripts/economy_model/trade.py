"""Shops and the boat in the model: the Kettle, the Market stall, buy orders and the Mainland.

Each function takes the running ``World`` (``world.py``). Prices follow the game: the stall
rule of ``MARKET_SCARCE``, wholesale at 70%, exports at 80%, duty to the Treasury.
"""

from __future__ import annotations

import math

from app import defaults

from .ledger import MAINLAND, TREASURY
from .rules import KETTLE_FOOD, price_of

__all__ = ["boat_price", "dock", "meal_price", "owner", "restock_kettle", "sell_surplus",
           "serve_meal", "stall_price", "trader_restock"]  # fmt: skip

WHOLESALE, EXPORT_SHARE, ORDER_SHARE = 0.7, 0.8, 0.8
KEEP, CARRY = 4, defaults.CARRY_LIMIT  # food a producer keeps to eat; most it can hold
OWNERS = {"cafe": "tilly", "market": "silas", "farm": "jonas", "port": "rosa"}


def _payee(w, seller: str) -> str:
    """Who is paid for a seller's goods: the Treasury for the common field and, under state
    jobs, for every workplace."""
    return TREASURY if seller == "public" or w.r.state_jobs else seller


def _round(x: float) -> int:
    return int(x + 0.5)


def owner(w, place: str) -> str:
    """The account a business's takings go to: its owner, or the Treasury under state jobs."""
    return TREASURY if w.r.state_jobs else OWNERS[place]


def stall_price(w, kind: str) -> int:
    base, stock = price_of(kind), w.stall[kind]
    target = w.r.market_stock.get(kind, 0)
    if stock <= defaults.MARKET_SCARCE:
        base *= 1.5
    elif w.r.scarcity_prices and target and stock > 2 * target:
        base *= 0.75
    return max(1, _round(base))


def boat_price(w, kind: str) -> int:
    return math.ceil(price_of(kind) * (1 + w.r.import_duty / 100))


def meal_price(w) -> int:
    price = w.r.meal_price
    shelf = [k for k, n in w.kettle.items() for _ in range(n)]
    if w.r.scarcity_prices and shelf:
        price = max(2, _round(sum(price_of(k) for k in shelf) / len(shelf) + w.r.margin))
    return min(price, w.r.meal_cap) if w.r.meal_cap else price


def serve_meal(w) -> bool:
    for kind in KETTLE_FOOD:
        if w.kettle[kind] > 0:
            w.kettle[kind] -= 1
            w.ledger.flows["meals"] += 1
            return True
    return False


def _buy_from(w, seller: str, kind: str, buyer: str, price: int) -> None:
    """Moves one ``kind`` from ``seller`` (a villager, public, boat or stall) to ``buyer``."""
    if seller == "boat":
        w.cargo[kind] -= 1
        base = price_of(kind)
        w.ledger.pay(buyer, MAINLAND, base)
        w.ledger.flows["duty"] += w.ledger.pay(buyer, TREASURY, price - base)
        w.ledger.flows["imports"] += base
        w.ledger.flows["food_imported"] += 1
    elif seller == "stall":
        w.stall[kind] -= 1
        w.ledger.sale(buyer, owner(w, "market"), price)
    elif seller == "public":
        w.public_store[kind] -= 1
        w.ledger.pay(buyer, TREASURY, price)
    elif w.r.state_jobs:
        w.v[seller].food[kind] -= 1
        w.ledger.pay(buyer, TREASURY, price)
    else:
        w.v[seller].food[kind] -= 1
        w.ledger.sale(buyer, seller, price)


def _kettle_offers(w) -> list[tuple[int, str, str]]:
    found = []
    usable = (*KETTLE_FOOD, "flour")  # the cook bakes flour into bread
    if w.r.buy_orders:
        for slug in ("jonas", "rosa"):
            p = w.v[slug]
            if p.alive and sum(p.food.values()) > KEEP:
                found += [(price_of(k), slug, k) for k in usable if p.food.get(k, 0) > 0]
        found += [(price_of(k), "public", k) for k in usable if w.public_store[k] > 0]
    if w.docked:
        found += [(boat_price(w, k), "boat", k) for k in usable if w.cargo[k] > 0]
    found += [(stall_price(w, k), "stall", k) for k in usable
              if w.stall[k] > defaults.MARKET_SCARCE]  # fmt: skip
    return sorted(found)


def restock_kettle(w, hour: int) -> None:
    """O3: the cook buys what she cooks with, cheapest first, up to her target shelf."""
    if not w.r.kettle_buys or not 6 <= hour < 20 or not w.v["tilly"].alive:
        return
    buyer = owner(w, "cafe")
    for _ in range(12):
        offers = _kettle_offers(w)
        if sum(w.kettle.values()) >= w.r.kettle_target or not offers:
            return
        price, seller, kind = offers[0]
        if w.ledger.balance(buyer) - price < 5:
            return
        _buy_from(w, seller, kind, buyer, price)
        w.kettle["bread" if kind == "flour" else kind] += 1


def dock(w) -> None:
    w.cargo.clear()
    w.cargo.update(w.r.manifest)
    w.boat_bought = 0
    if w.r.trader_restock and w.v["silas"].alive:
        trader_restock(w)


def trader_restock(w) -> None:
    """O4: at docking the trader fills his food targets from the cargo with his own cash."""
    buyer, targets = owner(w, "market"), w.r.market_stock
    food = [k for k in targets if k in (*KETTLE_FOOD, "flour")]
    for kind in sorted(food, key=lambda k: (price_of(k), w.stall[k] / targets[k])):
        price = max(1, _round(price_of(kind) * WHOLESALE))
        duty = _round(price * w.r.import_duty / 100)
        while w.stall[kind] < targets[kind] and w.cargo[kind] > 0:
            if w.ledger.balance(buyer) - price - duty < w.r.trader_float:
                return
            w.ledger.pay(buyer, MAINLAND, price)
            w.ledger.flows["duty"] += w.ledger.pay(buyer, TREASURY, duty)
            w.ledger.flows["imports"] += price
            w.ledger.flows["food_imported"] += 1
            w.cargo[kind] -= 1
            w.stall[kind] += 1


def sell_surplus(w) -> None:
    """Producers sell what they do not eat: to the trader's orders (O13), else to the boat."""
    sellers = [(s, w.v[s].food) for s in ("jonas", "rosa") if w.v[s].alive]
    sellers.append(("public", w.public_store))
    for slug, food in sellers:
        keep = 0 if slug == "public" else KEEP
        for kind in [k for k, n in food.items() for _ in range(n)]:
            if sum(food.values()) <= keep:
                break
            if not _sell_one(w, slug, kind):
                continue
        while sum(food.values()) > CARRY:  # spoils
            kind = max(food, key=food.get)
            food[kind] -= 1
            w.ledger.flows["wasted"] += 1


def _sell_one(w, seller: str, kind: str) -> bool:
    trader = owner(w, "market")
    target = w.r.market_stock.get(kind, 0)
    if w.r.buy_orders and w.v["silas"].alive and w.stall[kind] < target:
        price = max(1, _round(price_of(kind) * ORDER_SHARE))
        if w.ledger.balance(trader) - price >= w.r.trader_float:
            _take(w, seller, kind)
            w.stall[kind] += 1
            w.ledger.pay(trader, _payee(w, seller), price)
            return True
    if w.docked and w.boat_bought < w.r.boat_buys:
        price = max(1, _round(price_of(kind) * EXPORT_SHARE))
        duty = _round(price * w.r.export_duty / 100)
        _take(w, seller, kind)
        w.boat_bought += 1
        w.ledger.pay(MAINLAND, _payee(w, seller), price)
        w.ledger.flows["duty"] += w.ledger.pay(_payee(w, seller), TREASURY, duty)
        w.ledger.flows["exports"] += price
        return True
    return False


def _take(w, seller: str, kind: str) -> None:
    store = w.public_store if seller == "public" else w.v[seller].food
    store[kind] -= 1
