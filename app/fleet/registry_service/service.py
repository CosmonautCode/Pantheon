"""Facade of the registry domain."""

from __future__ import annotations

from pathlib import Path

from app.fleet.registry_service.functions import store as registry_store
from app.fleet.registry_service.functions import villagers as registry_villagers
from app.foundation.common_service.agents import AgentProfile

__all__ = ["RegistryManager"]


class RegistryManager:
    """Reads and changes the agent list and settings; stateless."""

    def open(self, path: Path) -> None:
        registry_store.configure(path)

    def agents(self, enabled_only: bool = True) -> list[AgentProfile]:
        return registry_store.agents(enabled_only)

    def update_agent(self, slug: str, **fields: object) -> bool:
        return registry_store.update_agent(slug, **fields)

    def roster(self) -> list[dict]:
        """Everyone who can take part in a new simulation (the factory roster)."""
        return [{"slug": v.slug, "name": v.name, "role": v.role, "colour": v.colour,
                 "home": v.home} for v in registry_villagers.VILLAGERS]  # fmt: skip

    def get_setting(self, key: str, default: str | None = None) -> str | None:
        return registry_store.get_setting(key, default)

    def set_setting(self, key: str, value: object) -> None:
        registry_store.set_setting(key, value)
