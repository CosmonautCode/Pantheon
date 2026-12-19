"""What villagers want from life, and how near they are (plan 39, feature 1)."""

from app.sim.ambition_service.service import AmbitionManager

__all__ = ["AmbitionManager", "get_ambition_manager"]

_manager = AmbitionManager()


def get_ambition_manager() -> AmbitionManager:
    return _manager
