"""Construction (doc 35 section 2): the village builds new places by government contract."""

from app.world.construction_service.service import ConstructionManager

__all__ = ["ConstructionManager", "get_construction_manager"]

_manager = ConstructionManager()


def get_construction_manager() -> ConstructionManager:
    return _manager
