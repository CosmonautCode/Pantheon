"""What a new simulation starts with (plan 18): the agents you chose (built-in ones and your
own from the library), a house each on the chosen map (shared when there are too few), and
the simulation's own copy of the map, so later edits to the map do not reach it.
"""

from __future__ import annotations

import json
from pathlib import Path

from app.config import Settings
from app.fleet.library_service import MapData, get_library_manager
from app.fleet.registry_service import get_registry_manager
from app.world.construction_service import get_construction_manager
from app.world.map_service import get_map_manager

__all__ = ["MAP_FILE", "load_map", "prepare"]

MAP_FILE = "map.json"  # the simulation's own copy of its map, in its folder


def prepare(settings: Settings, own: Settings, sim_id: str, map_key: str,
            villagers: list[str] | None) -> str:  # fmt: skip
    """Fill the new simulation's roster and store its map. Returns the key its world uses."""
    library, registry = get_library_manager(), get_registry_manager()
    built_in = {p.slug for p in registry.agents(enabled_only=False)}
    if villagers is not None:
        for profile in registry.agents(enabled_only=False):
            registry.update_agent(profile.slug, enabled=int(profile.slug in villagers))
        for profile in library.profiles(settings.LIBRARY_DIR, villagers):
            if profile.slug not in built_in:
                registry.add_agent(profile)
    copy = library.snapshot_map(map_key, sim_id)
    wanted = {p.slug: p.home for p in registry.agents()}
    for slug, home in library.houses(wanted, len(copy.homes)).items():
        if home != wanted[slug]:
            registry.update_agent(slug, home=home)
    (own.DATA_DIR / MAP_FILE).write_text(copy.model_dump_json(), encoding="utf-8")
    get_map_manager().register_map(copy)
    return copy.key


def load_map(own: Settings) -> None:
    """Make the simulation's own map playable again (when it is opened). An older simulation
    without a copy uses the map it names, as before."""
    path: Path = own.DATA_DIR / MAP_FILE
    if path.is_file():
        data = MapData.model_validate(json.loads(path.read_text("utf-8")))
        # Doc 35: the places this world has built (or is building) stand again.
        get_map_manager().register_map(get_construction_manager().overlay(data))
        get_construction_manager().name_sites()
