"""What a building holds, set by the Overseer from the building's popup: the Market stall's
stock, a shop's shelf, a house's pantry, and the prices a shop charges."""

from __future__ import annotations

from collections import Counter

from app.foundation.database_service.repositories import bodies, hall_store, items
from app.world.economy_service import get_economy_manager
from app.world.item_service.functions import bar, catalogue
from app.world.village_service import get_village_manager

__all__ = ["set_prices", "set_stock", "stock_of"]


def _holder(place: str) -> tuple[str | None, str]:
    """``(owner, held_in)`` of the goods a building holds."""
    if place == hall_store.HALL:
        return hall_store.HALL, hall_store.STORE
    if place.startswith("home_"):
        number = int(place.split("_")[1])
        resident = next((b.slug for b in bodies.all_bodies() if b.home == number), None)
        return resident, "home"
    return get_economy_manager().shop_owner(place), "shop"


def stock_of(place: str) -> dict[str, int]:
    if place == "market":
        return get_village_manager().market_stock()
    if place == "port":
        return get_village_manager().boat_manifest()
    owner, held_in = _holder(place)
    held = dict(Counter(i["kind"] for i in items.held(owner, held_in))) if owner else {}
    return held | ({bar.DRINK: bar.count()} if place == "tavern" else {})


def set_stock(place: str, counts: dict[str, int]) -> dict[str, int]:
    """Set how many of each item the building holds (unknown items are refused)."""
    counts = dict(counts)
    drinks = counts.pop(bar.DRINK, None) if place == "tavern" else None
    unknown = [k for k in counts if catalogue.get(k) is None]
    if unknown:
        raise ValueError(f"unknown items: {', '.join(unknown)}")
    clean = {catalogue.get(k).kind: max(0, int(n)) for k, n in counts.items()}
    if place == "market":
        return get_village_manager().set_market_stock(clean)
    if place == "port":
        return get_village_manager().set_boat_manifest(clean)
    if drinks is not None:
        bar.set_count(drinks)
        if not clean:
            return stock_of(place)
    owner, held_in = _holder(place)
    if owner is None:
        raise ValueError("nobody keeps goods here")
    have = Counter(i["kind"] for i in items.held(owner, held_in))
    for kind, want in clean.items():
        for _ in range(want - have.get(kind, 0)):
            items.add(kind, owner, held_in=held_in)
        for _ in range(have.get(kind, 0) - want):
            found = items.take_one(owner, kind, held_in)
            if found is not None:
                items.move(found, None, "gone")
    return stock_of(place)


def set_prices(place: str, prices: dict[str, int]) -> None:
    for item, price in prices.items():
        get_economy_manager().override_price(place, item, int(price))
