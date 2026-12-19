"""The neighbouring island (plan 39, feature 13): a model of rules, with no AI calls."""

from app.world.neighbour_service.service import NeighbourManager

__all__ = ["NeighbourManager", "get_neighbour_manager"]

_manager = NeighbourManager()


def get_neighbour_manager() -> NeighbourManager:
    return _manager
