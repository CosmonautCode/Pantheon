"""The village as a whole: clock, population, snapshot."""

from app.world.village_service.service import VillageManager

__all__ = ["VillageManager", "get_village_manager"]

_manager = VillageManager()


def get_village_manager() -> VillageManager:
    return _manager
