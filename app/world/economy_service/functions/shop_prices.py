"""Prices set by shopkeepers (plan 14 E10). The owner of a shop sets prices at their own place,
within half to three times the base price. Stored in ``world_state`` as {place: {item: €}}.
"""

from __future__ import annotations

import json

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.repositories import world_state

__all__ = ["HIGH", "LOW", "SHOPS", "get", "override", "owner_of", "owners", "set_owners",
           "set_price"]  # fmt: skip

LOW, HIGH = 0.5, 3.0
SHOPS = ("cafe", "market", "tavern", "black_market", "press")
_owners: dict[str, str] = {}


def set_owners(workplaces: dict[str, str]) -> None:
    _owners.clear()
    _owners.update({place: slug for slug, place in workplaces.items() if place in SHOPS})


def owner_of(place: str) -> str | None:
    return _owners.get(place)


def owners() -> set[str]:
    return set(_owners.values())


def _load() -> dict[str, dict[str, int]]:
    try:
        return json.loads(world_state.get("shop_prices") or "{}")
    except DatabaseNotConfigured:
        return {}


def get(place: str, item: str, base: int) -> int:
    """The shop's price for ``item``, or ``base`` when the owner has not set one."""
    return int(_load().get(place, {}).get(item, base))


def set_price(place: str, item: str, price: int, base: int) -> tuple[int, int]:
    """Set a price within the limits. Returns ``(old, new)``."""
    if not LOW * base <= price <= HIGH * base:
        raise Refused(
            f"Keep the price between €{max(1, round(LOW * base))} and "
            f"€{round(HIGH * base)} (the usual price is €{base})."
        )
    found = _load()
    old = int(found.get(place, {}).get(item, base))
    found.setdefault(place, {})[item] = int(price)
    world_state.set_value("shop_prices", json.dumps(found))
    return old, int(price)


def override(place: str, item: str, price: int) -> None:
    """The Overseer's price, with no limits."""
    found = _load()
    found.setdefault(place, {})[item] = max(0, int(price))
    world_state.set_value("shop_prices", json.dumps(found))
