"""SQLite connections for any file (copied from HyenaBot ``connection.py``).

Autocommit mode, so every transaction is explicit: ``write()`` opens ``BEGIN IMMEDIATE`` and
commits or rolls back as one unit.

Each thread keeps one open connection per database file and reuses it. Opening and closing a
connection for every read was most of the time a page took (each close checkpoints the write-ahead
log): a world snapshot opened 182 of them. ``close_all`` closes them, and every database's
``configure`` and ``reset`` calls it, so a closed simulation leaves no file open (Windows would
not let its folder be deleted).
"""

from __future__ import annotations

import asyncio
import sqlite3
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TypeVar

from app.foundation.database_service.errors import DatabaseError

__all__ = ["BUSY_TIMEOUT_MS", "close_all", "connect", "run_sync", "write"]

T = TypeVar("T")
BUSY_TIMEOUT_MS = 5000
_open_conns: dict[tuple[int, str], sqlite3.Connection] = {}  # (thread, file): connection
_lock = threading.Lock()


def _open(path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(path), timeout=BUSY_TIMEOUT_MS / 1000, isolation_level=None,
                           check_same_thread=False)  # fmt: skip
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def _conn(path: Path) -> sqlite3.Connection:
    """This thread's connection to ``path`` (opened once). Only this thread uses it, so the
    ``check_same_thread=False`` above is only for ``close_all`` from another thread."""
    key = (threading.get_ident(), str(path))
    with _lock:
        found = _open_conns.get(key)
    if found is None:
        found = _open(path)
        with _lock:
            _open_conns[key] = found
    return found


def close_all() -> None:
    """Close every cached connection, in every thread."""
    with _lock:
        found = list(_open_conns.values())
        _open_conns.clear()
    for conn in found:
        try:
            conn.close()
        except sqlite3.Error:
            pass  # already closed or busy: it is dropped from the cache either way


@contextmanager
def connect(path: Path) -> Iterator[sqlite3.Connection]:
    """Yield this thread's autocommit connection. sqlite errors become ``DatabaseError``."""
    try:
        yield _conn(path)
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
