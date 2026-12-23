"""What people say about each other, and what they would rather nobody knew (plan 39, feature 4)."""

from app.sim.rumour_service.service import RumourManager

__all__ = ["RumourManager", "get_rumour_manager"]

_manager = RumourManager()


def get_rumour_manager() -> RumourManager:
    return _manager
