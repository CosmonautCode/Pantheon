"""The agents and the world settings (``registry.db``)."""

from app.fleet.registry_service.service import RegistryManager

__all__ = ["RegistryManager", "get_registry_manager"]

_manager = RegistryManager()


def get_registry_manager() -> RegistryManager:
    return _manager
