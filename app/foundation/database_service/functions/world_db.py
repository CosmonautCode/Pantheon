"""The world's database, ``world.db``: the shared truth. One per process."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.functions import sqlite

__all__ = ["configure", "connect", "path", "reset", "write"]

_path: Path | None = None


def configure(db_path: Path) -> None:
    global _path
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    sqlite.close_all()  # another world: nothing of the last one stays open
    _path = db_path


def reset() -> None:
    global _path
    sqlite.close_all()  # a closed simulation leaves no file open
    _path = None


def path() -> Path:
    if _path is None:
        raise DatabaseNotConfigured("no world database is configured")
    return _path


@contextmanager
def connect() -> Iterator[sqlite3.Connection]:
    with sqlite.connect(path()) as conn:
        yield conn


@contextmanager
def write() -> Iterator[sqlite3.Connection]:
    with sqlite.write(path()) as conn:
        yield conn
