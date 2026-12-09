"""A simulation's own settings (plan 16), stored in its world database."""

from app.foundation.sim_settings_service.service import SimSettingsManager

__all__ = ["SimSettingsManager", "get_sim_settings_manager"]

_manager = SimSettingsManager()


def get_sim_settings_manager() -> SimSettingsManager:
    return _manager
