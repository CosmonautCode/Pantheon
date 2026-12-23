"""Sharing (plan 39, feature 20): one file for a villager, a map, a scenario or a whole save."""

from app.fleet.library_service import get_library_manager
from app.fleet.share_service.service import ShareManager

__all__ = ["ShareManager", "get_share_manager"]

_manager = ShareManager(library=get_library_manager())


def get_share_manager() -> ShareManager:
    return _manager
