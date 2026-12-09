"""Facade of the simulation settings: the values each simulation chooses for app/defaults.py."""

from __future__ import annotations

from typing import Any

from app.foundation.database_service.repositories import sim_settings as settings_store
from app.foundation.sim_settings_service.functions import catalogue as settings_catalogue

__all__ = ["SimSettingsManager"]


class SimSettingsManager:
    """Reads and writes the open simulation's settings; stateless."""

    def catalogue(self, factory_only: bool = False) -> list[dict[str, Any]]:
        return settings_catalogue.catalogue(factory_only)

    def validate(self, values: dict[str, Any]) -> dict[str, Any]:
        return settings_catalogue.validate(values)

    def saved(self) -> dict[str, Any]:
        return settings_store.all_values()

    def set_values(self, values: dict[str, Any]) -> dict[str, Any]:
        clean = settings_catalogue.validate(values)
        settings_store.set_values(clean)
        return clean

    def reset(self, keys: list[str] | None = None) -> None:
        settings_store.clear(keys)
