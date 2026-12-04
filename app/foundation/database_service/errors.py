"""Typed errors for the database domain."""

from __future__ import annotations

__all__ = ["DatabaseError", "DatabaseNotConfigured", "MigrationError"]


class DatabaseError(Exception):
    """A sqlite operation failed."""


class DatabaseNotConfigured(DatabaseError):
    """No database file is set for this world or agent."""


class MigrationError(DatabaseError):
    """A migration file is missing, changed after it ran, or failed."""
