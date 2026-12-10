"""The village map: places, tiles, paths, hearing, weather."""

from app.world.map_service.service import MapData, MapManager, Place

__all__ = ["MapData", "MapManager", "Place", "get_map_manager"]

_manager = MapManager()


def get_map_manager() -> MapManager:
    return _manager
