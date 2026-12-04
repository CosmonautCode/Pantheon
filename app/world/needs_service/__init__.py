"""Health and needs: decay, collapse, fading (doc 04)."""

from app.world.needs_service.service import NeedsManager

__all__ = ["NeedsManager", "get_needs_manager"]

_manager = NeedsManager()


def get_needs_manager() -> NeedsManager:
    return _manager
