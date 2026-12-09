"""App-wide settings in ``app.db`` (plan 16): the model, keys, pacing and sharing."""

from app.foundation.app_settings_service.service import AppSettingsManager

__all__ = ["AppSettingsManager", "get_app_settings_manager"]

_manager = AppSettingsManager()


def get_app_settings_manager() -> AppSettingsManager:
    return _manager
