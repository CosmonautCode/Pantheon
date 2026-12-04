"""Facade of the database domain. Repositories are read directly by the domains above."""

from __future__ import annotations

from pathlib import Path

from app.foundation.database_service.errors import (
    DatabaseError,
    DatabaseNotConfigured,
    MigrationError,
)
from app.foundation.database_service.functions import setup as db_setup

__all__ = ["DatabaseError", "DatabaseManager", "DatabaseNotConfigured", "MigrationError"]


class DatabaseManager:
    """Opens databases; stateless."""

    def open_world(self, path: Path) -> list[str]:
        return db_setup.open_world(path)

    def open_agent(self, path: Path) -> list[str]:
        return db_setup.open_agent(path)
