"""Facade of the app settings (plan 16): stored in ``app.db``; keys encrypted at rest."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.foundation.app_settings_service.functions import secrets as app_secrets
from app.foundation.app_settings_service.functions import store as app_store

__all__ = ["AppSettingsManager"]


class AppSettingsManager:
    """Reads and writes the app's own settings; stateless."""

    def open(self, path: Path) -> None:
        app_store.configure(path)

    def folder(self) -> Path:
        """The app's own data folder (beside ``app.db``): models live in ``models/`` here."""
        return app_store.path().parent

    def values(self) -> dict[str, Any]:
        """Every setting, with the keys masked (safe to show)."""
        found = app_store.get()
        found["nvidia_keys"] = [app_secrets.mask(k) for k in self.api_keys()]
        return found

    def set_values(self, values: dict[str, Any]) -> dict[str, Any]:
        app_store.set_values({k: v for k, v in values.items() if k != "nvidia_keys"})
        return self.values()

    def api_keys(self) -> list[str]:
        """The keys in full, for configuring the model client only."""
        return [app_secrets.decrypt(k) for k in app_store.get()["nvidia_keys"]]

    def add_key(self, key: str) -> None:
        key = key.strip()
        if not key:
            raise ValueError("an empty key")
        if key in self.api_keys():
            return
        stored = app_store.get()["nvidia_keys"]
        app_store.set_values({"nvidia_keys": [*stored, app_secrets.encrypt(key)]})

    def remove_key(self, index: int) -> None:
        stored = app_store.get()["nvidia_keys"]
        if not 0 <= index < len(stored):
            raise IndexError("no such key")
        app_store.set_values({"nvidia_keys": stored[:index] + stored[index + 1 :]})
