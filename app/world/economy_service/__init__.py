"""Cash (euros, written €12), the Treasury, purchases (doc 04)."""

from app.world.economy_service.service import EconomyManager

__all__ = ["EconomyManager", "get_economy_manager"]

_manager = EconomyManager()


def get_economy_manager() -> EconomyManager:
    return _manager
