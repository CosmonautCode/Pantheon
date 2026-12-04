"""SQLite connections for any file (copied from HyenaBot ``connection.py``).

One short-lived connection per operation, in autocommit mode, so every transaction is
explicit: ``write()`` opens ``BEGIN IMMEDIATE`` and commits or rolls back as one unit.
"""

from __future__ import annotations

import asyncio
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any, TypeVar

from app.foundation.database_service.errors import DatabaseError

__all__ = ["BUSY_TIMEOUT_MS", "connect", "run_sync", "write"]

T = TypeVar("T")
BUSY_TIMEOUT_MS = 5000


def _open(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=BUSY_TIMEOUT_MS / 1000, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
    return conn


@contextmanager
def connect(path: Path) -> Iterator[sqlite3.Connection]:
    """Yield an autocommit connection. sqlite errors become ``DatabaseError``."""
    try:
        with closing(_open(path)) as conn:
            yield conn
    except sqlite3.Error as err:
        raise DatabaseError(f"{err} ({path.name})") from err


@contextmanager
def write(path: Path) -> Iterator[sqlite3.Connection]:
    """Yield a connection inside one ``BEGIN IMMEDIATE`` transaction."""
    with connect(path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        try:
            yield conn
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        conn.execute("COMMIT")


async def run_sync(fn: Callable[..., T], *args: Any, **kwargs: Any) -> T:
    """Run blocking database work off the event loop."""
    return await asyncio.to_thread(fn, *args, **kwargs)
