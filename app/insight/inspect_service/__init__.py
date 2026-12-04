"""Read-only views of agents and their turns."""

from app.insight.inspect_service.service import InspectManager

__all__ = ["InspectManager", "get_inspect_manager"]

_manager = InspectManager()


def get_inspect_manager() -> InspectManager:
    return _manager
