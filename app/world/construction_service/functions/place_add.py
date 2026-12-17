"""Changing the island's map while a world plays (doc 35 section 2): a building site appears, and
later the finished place takes its spot. The changes are kept in ``world_state["built_places"]``
and laid over the simulation's own copy of the map whenever it is opened (``overlay``), so the
copy on disk is never rewritten. A world on a built-in map (an old save with no copy of its own)
cannot change its map."""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import world_state
from app.world.map_service import MapData, get_map_manager

__all__ = ["add_home", "add_place", "can_change", "overlay", "remove_place"]


def _load() -> dict:
    found = json.loads(world_state.get("built_places") or "{}")
    return {"places": found.get("places", {}), "homes": found.get("homes", []),
            "removed": found.get("removed", [])}  # fmt: skip


def _save(found: dict) -> None:
    world_state.set_value("built_places", json.dumps(found))


def overlay(data: MapData) -> MapData:
    """The map with every place built (or still being built) in this world."""
    found = _load()
    places = {k: v for k, v in data.places.items() if k not in found["removed"]}
    places.update({k: tuple(v) for k, v in found["places"].items()})
    homes = list(data.homes) + [tuple(h) for h in found["homes"] if tuple(h) not in data.homes]
    return data.model_copy(update={"places": places, "homes": homes})


def can_change() -> bool:
    maps = get_map_manager()
    return not maps.map_data(maps.current_map()).builtin


def _apply() -> None:
    maps = get_map_manager()
    maps.register_map(overlay(maps.map_data(maps.current_map())))


def add_place(key: str, x: int, y: int, w: int, h: int) -> None:
    found = _load()
    found["places"][key] = [x, y, w, h]
    found["removed"] = [k for k in found["removed"] if k != key]
    _save(found)
    _apply()


def remove_place(key: str) -> None:
    found = _load()
    found["places"].pop(key, None)
    if key not in found["removed"]:
        found["removed"].append(key)
    _save(found)
    _apply()


def add_home(x: int, y: int) -> str:
    """A new house. Returns its key (the next ``home_<n>``)."""
    found = _load()
    found["homes"].append([x, y])
    _save(found)
    _apply()
    homes = [p for p in get_map_manager().places() if p.kind == "home"]
    return max(homes, key=lambda p: int(p.key.split("_")[1])).key
