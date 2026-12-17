"""Each agent's own database, ``agents/<slug>/agent.db``: what it knows and feels."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.foundation.common_service import agents
from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.functions import sqlite

__all__ = ["configure", "connect", "path", "reset", "write"]

_path: agents.PerAgent[Path | None] = agents.PerAgent(lambda: None)


def configure(db_path: Path) -> None:
    """Set the current agent's database file."""
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _path.set(db_path)


def reset() -> None:
    sqlite.close_all()
    _path.reset()


def path() -> Path:
    found = _path.get()
    if found is None:
        raise DatabaseNotConfigured(f"no database is configured for '{agents.current()}'")
    return found


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    with sqlite.connect(path()) as conn:
        yield conn


@contextmanager
def write() -> Iterator[sqlite3.Connection]:
    with sqlite.write(path()) as conn:
        yield conn
