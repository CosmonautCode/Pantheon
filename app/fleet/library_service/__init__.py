"""The maps and agents made in the editors (plan 18)."""

from app.fleet.library_service.service import AgentData, LibraryManager, MapData
from app.fleet.registry_service import get_registry_manager
from app.sim.scenario_service import get_scenario_manager
from app.world.map_service import get_map_manager
from app.world.work_service import get_work_manager

__all__ = ["AgentData", "LibraryManager", "MapData", "get_library_manager"]

_manager = LibraryManager(
    maps=get_map_manager(), registry=get_registry_manager(), work=get_work_manager(),
    scenarios=get_scenario_manager(),
)


def get_library_manager() -> LibraryManager:
    return _manager
