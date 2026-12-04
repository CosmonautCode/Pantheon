"""Village events and joint projects (doc 05 sections 5 and 6)."""

from app.world.gathering_service.service import GatheringManager

__all__ = ["GatheringManager", "get_gathering_manager"]

_manager = GatheringManager()


def get_gathering_manager() -> GatheringManager:
    return _manager
