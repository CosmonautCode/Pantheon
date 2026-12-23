"""Facade of the app settings (plan 16): stored in ``app.db``; keys encrypted at rest."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from app.foundation.app_settings_service.functions import providers as app_providers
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
        found["nvidia_keys"] = [app_secrets.mask(k) for k in self.api_keys("nvidia")]
        found["provider_keys"] = {
            p: [app_secrets.mask(app_secrets.decrypt(k)) for k in keys]
            for p, keys in found["provider_keys"].items()
        }
        return found

    def set_values(self, values: dict[str, Any]) -> dict[str, Any]:
        hidden = ("nvidia_keys", "provider_keys", "provider_setup", "llm_provider")
        app_store.set_values({k: v for k, v in values.items() if k not in hidden})
        return self.values()

    def api_keys(self, provider: str | None = None) -> list[str]:
        """The keys in full, for configuring the model client only. Default: the active
        provider's (plan 41)."""
        saved = app_store.get()
        stored = app_providers.stored_keys(saved, provider or saved["llm_provider"])
        return [app_secrets.decrypt(k) for k in stored]

    def provider(self) -> str:
        """The active online provider: a preset id (plan 41)."""
        return app_store.get()["llm_provider"]

    def switch_provider(self, provider: str, defaults: dict[str, Any]) -> dict[str, Any]:
        """Keep the old provider's setup, bring back ``provider``'s (or ``defaults``)."""
        app_providers.switch(provider, defaults)
        return self.values()

    def add_key(self, key: str) -> None:
        """A key for the active provider."""
        key = key.strip()
        if not key:
            raise ValueError("an empty key")
        if key in self.api_keys():
            return
        provider = self.provider()
        stored = app_providers.stored_keys(app_store.get(), provider)
        app_providers.set_stored_keys(provider, [*stored, app_secrets.encrypt(key)])

    def remove_key(self, index: int) -> None:
        provider = self.provider()
        stored = app_providers.stored_keys(app_store.get(), provider)
        if not 0 <= index < len(stored):
            raise IndexError("no such key")
        app_providers.set_stored_keys(provider, stored[:index] + stored[index + 1 :])
