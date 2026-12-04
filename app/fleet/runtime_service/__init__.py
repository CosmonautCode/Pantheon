"""Open, run, pause, step and stop the world."""

from app.fleet.runtime_service.service import RuntimeManager

__all__ = ["RuntimeManager", "get_runtime_manager"]

_manager = RuntimeManager()


def get_runtime_manager() -> RuntimeManager:
    return _manager
