"""The Market trader's stall stock, the boat's cargo list and the cargo on board. The stalls
sell only what is on them; the boat brings imports for sale each morning it docks. All kept in
``world_state`` and set from the Economy page.
"""

from __future__ import annotations

import json

from app import defaults
from app.foundation.database_service.repositories import world_state
from app.world.map_service import get_map_manager as seasons_map

__all__ = [
    "add", "cargo", "manifest", "set_manifest",
    "set_stock", "stock", "take", "take_cargo", "unload",
]  # fmt: skip


COATS = 3  # on the boat each morning in autumn and winter


def _set(key: str, values: dict[str, int]) -> None:
    world_state.set_value(key, json.dumps(values))


def _get(key: str, default: dict[str, int]) -> dict[str, int]:
    raw = world_state.get(key)
    return json.loads(raw) if raw else dict(default)


def stock() -> dict[str, int]:
    return _get("market_stock", defaults.MARKET_STOCK)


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
    return _get("boat_manifest", defaults.MANIFEST)


def set_manifest(values: dict[str, int]) -> dict[str, int]:
    clean = {k: max(0, int(v)) for k, v in values.items() if int(v) > 0}
    world_state.set_value("boat_manifest", json.dumps(clean))
    return clean


def unload() -> dict[str, int]:
    """The boat arrives with its manifest as cargo for sale (plan 15: the Market trader buys
    what he can afford; the rest stays on the boat until it leaves)."""
    share = float(world_state.get("boat_load_share") or 1)  # half in an Altis strike (diplomacy)
    cargo = {k: round(n * share) for k, n in manifest().items() if round(n * share) > 0}
    now = world_state.get_int("round", 0)
    if seasons_map().days_to_winter(now) or seasons_map().is_winter(now):
        cargo["coat"] = cargo.get("coat", 0) + COATS  # plan 39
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
