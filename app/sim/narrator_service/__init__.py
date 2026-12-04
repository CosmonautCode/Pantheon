"""The Overseer and the system characters (Clerk, Warden, Printer)."""

from app.sim.narrator_service.service import NarratorManager

__all__ = ["NarratorManager", "get_narrator_manager"]

_manager = NarratorManager()


def get_narrator_manager() -> NarratorManager:
    return _manager
