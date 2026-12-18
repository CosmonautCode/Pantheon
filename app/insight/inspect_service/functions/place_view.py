"""What a building holds, for the card that opens when you click it on the map."""

from __future__ import annotations

from collections import Counter
from typing import Any

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies, custom_items, events, items
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["place"]


def _stock(place_key: str) -> list[dict[str, Any]]:
    economy, village = get_economy_manager(), get_village_manager()
    prices = {i["kind"]: i["price"] for i in get_item_manager().catalogue()}
    if place_key == "market":
        return [{"item": k, "count": n,
                 "price": economy.shop_price("market", k, village.price(k, prices.get(k, 1)))}
                for k, n in sorted(village.market_stock().items())]  # fmt: skip
    if place_key == "cafe":
        meal = village.price("meal", economy.rules()["meal"])
        return [{"item": "hot meal", "price": economy.shop_price("cafe", "meal", meal)},
                {"item": "drink", "price": economy.shop_price("cafe", "drink", 1)}]  # fmt: skip
    if place_key == "tavern":
        return [{"item": "drink", "count": get_item_manager().drinks(),
                 "price": economy.shop_price("tavern", "drink", 3)}]  # fmt: skip
    if place_key == "black_market":
        return [{"item": c["name"], "price": economy.shop_price(
                    "black_market", c["kind"], round(c["price"] * 1.5))}
                for c in custom_items.all_items() if not c["boat"]]  # fmt: skip
    if place_key == "port":
        return [{"item": k, "count": n, "note": "the boat brings"}
                for k, n in sorted(village.boat_manifest().items()) if n]  # fmt: skip
    return []


def _person(b) -> dict[str, Any]:
    """Someone at a place, for the cards: who, asleep or awake (and since when), and what they
    mean to do, in their own words (their intention)."""
    found = {"slug": b.slug, "name": b.name, "status": b.status, "intention": b.intention,
             "colour": agents.profile(b.slug).colour}  # fmt: skip
    if b.status == "asleep":
        slept = events.last_by(b.slug, "slept")
        found["since"] = f"{village_time.hour_of(slept['round']):02d}:00" if slept else None
    return found


def place(key: str) -> dict[str, Any] | None:
    found = get_map_manager().place(key)
    if found is None:
        return None
    maps, village = get_map_manager(), get_village_manager()
    info: dict[str, Any] = {"key": key, "name": found.name, "kind": found.kind,
                            "blurb": found.blurb, "hours": maps.hours_of(key),
                            "closed": key in village.closed_now()}  # fmt: skip
    info["items"] = sorted(i["kind"] for i in get_item_manager().catalogue())
    info["people"] = [_person(b) for b in bodies.at_place(key)]
    if found.kind == "home":
        number = int(key.split("_")[1])
        residents = [b for b in bodies.all_bodies() if b.home == number]
        info["residents"] = [b.name for b in residents]
        info["household"] = [{"slug": b.slug, "name": b.name,
                              "colour": agents.profile(b.slug).colour}
                             for b in residents if not b.is_dead]  # fmt: skip
        info["stored"] = dict(Counter(i["kind"] for b in residents
                                      for i in items.held(b.slug, "home")))  # fmt: skip
        info["held"] = get_item_manager().place_stock(key)
        info["condition"] = village.condition(key)
        return info
    info["condition"] = village.condition(key)
    info["stock"] = _stock(key)
    info["held"] = get_item_manager().place_stock(key)  # what it holds, editable
    owner = get_economy_manager().shop_owner(key)
    info["owner"] = agents.name_of(owner) if owner else None
    if key == "bank":
        info["bank"] = get_economy_manager().bank_view() | {"savings": None}
    return info
