"""The Market's stock and the supply boat's cargo list. The stalls sell only what is on
them; the boat unloads its cargo into the Market each morning it docks. Both are kept in
``world_state`` and set from the Economy page.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import world_state

__all__ = [
    "MANIFEST", "SCARCE", "START_STOCK", "add", "manifest", "set_manifest", "set_stock",
    "stock", "take", "unload",
]  # fmt: skip

START_STOCK = {"flour": 8, "vegetables": 8, "construction_material": 4,
               "bread": 8, "apple": 8, "fish": 4, "tea": 6, "medicine": 2, "book": 2,
               "parts": 4, "flowers": 3}  # fmt: skip
MANIFEST = {"flour": 6, "vegetables": 6, "construction_material": 4,
            "bread": 10, "apple": 6, "fish": 6, "tea": 6, "medicine": 3, "book": 1,
            "parts": 6, "flowers": 2}  # fmt: skip
SCARCE = 2  # at or below this many on the stall, prices rise by half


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
    cargo = manifest()
    found = stock()
    for kind, count in cargo.items():
        found[kind] = found.get(kind, 0) + count
    set_stock(found)
    return cargo
