"""The Market trader's stall stock, the boat's cargo list and the cargo on board. The stalls
sell only what is on them; the boat brings imports for sale each morning it docks. All kept in
``world_state`` and set from the Economy page.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import world_state

__all__ = [
    "MANIFEST", "SCARCE", "START_STOCK", "add", "cargo", "manifest", "set_manifest",
    "set_stock", "stock", "take", "take_cargo", "unload",
]  # fmt: skip

START_STOCK = {"flour": 8, "vegetables": 8, "construction_material": 4,
               "bread": 8, "apple": 8, "fish": 4, "tea": 6, "medicine": 2, "book": 2,
               "parts": 4, "flowers": 3, "backpack": 1}  # fmt: skip
# Imports: what the island cannot make. Food comes from the Farm and the Harbour (plan 15).
MANIFEST = {"tea": 6, "medicine": 4, "book": 1, "construction_material": 3, "parts": 2}
SCARCE = 2  # at or below this many on the stall, prices rise by half


def _set(key: str, values: dict[str, int]) -> None:
    world_state.set_value(key, json.dumps(values))


def _get(key: str, default: dict[str, int]) -> dict[str, int]:
    raw = world_state.get(key)
    return json.loads(raw) if raw else dict(default)


def stock() -> dict[str, int]:
    return _get("market_stock", START_STOCK)


def set_stock(values: dict[str, int]) -> dict[str, int]:
    clean = {k: max(0, int(v)) for k, v in values.items()}
    world_state.set_value("market_stock", json.dumps(clean))
    return clean


def take(kind: str) -> bool:
    found = stock()
    if found.get(kind, 0) <= 0:
        return False
    found[kind] -= 1
    set_stock(found)
    return True


def add(kind: str, count: int = 1) -> None:
    found = stock()
    found[kind] = found.get(kind, 0) + count
    set_stock(found)


def manifest() -> dict[str, int]:
    return _get("boat_manifest", MANIFEST)


def set_manifest(values: dict[str, int]) -> dict[str, int]:
    clean = {k: max(0, int(v)) for k, v in values.items() if int(v) > 0}
    world_state.set_value("boat_manifest", json.dumps(clean))
    return clean


def unload() -> dict[str, int]:
    """The boat arrives with its manifest as cargo for sale (plan 15: the Market trader buys
    what he can afford; the rest stays on the boat until it leaves)."""
    cargo = {k: n for k, n in manifest().items() if n > 0}
    _set("boat_cargo", cargo)
    return cargo


def cargo() -> dict[str, int]:
    return _get("boat_cargo", {})


def take_cargo(kind: str) -> bool:
    found = cargo()
    if found.get(kind, 0) <= 0:
        return False
    found[kind] -= 1
    _set("boat_cargo", found)
    return True
