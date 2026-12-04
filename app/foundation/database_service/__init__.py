"""The world database and one database per agent."""

from app.foundation.database_service.service import DatabaseManager

__all__ = ["DatabaseManager", "get_database_manager"]

_manager = DatabaseManager()


def get_database_manager() -> DatabaseManager:
    return _manager
