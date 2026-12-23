"""Keys and setup by online provider (plan 41).

NVIDIA's keys stay in ``nvidia_keys`` (older saves, the ``.env`` names). Every other provider's
keys are in ``provider_keys[preset]``. The active provider's address, model and pace are the
``llm_*`` values. A switch keeps them in ``provider_setup[old]`` and brings back the new
provider's, or the defaults the caller gives (the preset's).
"""

from __future__ import annotations

from typing import Any

from app.foundation.app_settings_service.functions import store as app_store

__all__ = ["SETUP_KEYS", "set_stored_keys", "stored_keys", "switch"]

SETUP_KEYS = ("llm_base_url", "llm_model", "llm_rpm", "llm_concurrency")
NVIDIA = "nvidia"


def stored_keys(saved: dict[str, Any], provider: str) -> list[str]:
    """The provider's encrypted keys."""
    if provider == NVIDIA:
        return list(saved["nvidia_keys"])
    return list(saved["provider_keys"].get(provider, []))


def set_stored_keys(provider: str, keys: list[str]) -> None:
    if provider == NVIDIA:
        app_store.set_values({"nvidia_keys": keys})
        return
    others = dict(app_store.get()["provider_keys"])
    others[provider] = keys
    app_store.set_values({"provider_keys": others})


def switch(provider: str, defaults: dict[str, Any]) -> None:
    """Make ``provider`` the active one. ``defaults``: its ``llm_*`` values if never used."""
    saved = app_store.get()
    old = saved["llm_provider"]
    if old == provider:
        return
    setups = dict(saved["provider_setup"])
    setups[old] = {k: saved[k] for k in SETUP_KEYS}
    mine = {**{k: v for k, v in defaults.items() if k in SETUP_KEYS}, **setups.get(provider, {})}
    app_store.set_values({**mine, "llm_provider": provider, "provider_setup": setups})
