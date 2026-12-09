"""The world database and one database per agent."""

from app.foundation.database_service.repositories import sim_settings  # serves app.defaults
from app.foundation.database_service.service import DatabaseManager

__all__ = ["DatabaseManager", "get_database_manager", "sim_settings"]

_manager = DatabaseManager()


def get_database_manager() -> DatabaseManager:
    return _manager
