"""SQLite storage for memories: ``agents/<slug>/memory_store.db``, one per agent."""

from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path

from app.foundation.common_service import agents
from app.mind.memory_service.errors import MemoryStoreNotConfigured
from app.mind.memory_service.models.memory import MemoryRecord

__all__ = ["FIELDS", "add", "all_memories", "archive", "configure", "count", "reset"]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,
    embedding BLOB NOT NULL,
    round INTEGER NOT NULL DEFAULT 0,
    kind TEXT NOT NULL DEFAULT 'memory',
    source_agent TEXT,
    chain TEXT,
    about TEXT,
    confidence REAL NOT NULL DEFAULT 1.0,
    secret INTEGER NOT NULL DEFAULT 0,
    archived INTEGER NOT NULL DEFAULT 0
)
"""
FIELDS = frozenset({"round", "kind", "source_agent", "chain", "about", "confidence", "secret"})
_path: agents.PerAgent[Path | None] = agents.PerAgent(lambda: None)


def configure(db_path: Path) -> None:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _path.set(db_path)
    with closing(_connect()) as conn, conn:
        conn.execute(_SCHEMA)


def reset() -> None:
    _path.reset()


def _connect() -> sqlite3.Connection:
    path = _path.get()
    if path is None:
        raise MemoryStoreNotConfigured(f"no memory store is configured for '{agents.current()}'")
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    return conn


def add(content: str, embedding: bytes, **provenance: object) -> int:
    unknown = set(provenance) - FIELDS
    if unknown:
        raise ValueError(f"unknown memory fields: {sorted(unknown)}")
    fields = {"content": content, "embedding": sqlite3.Binary(embedding), **provenance}
    names = ", ".join(fields)
    marks = ", ".join(f":{name}" for name in fields)
    with closing(_connect()) as conn, conn:
        cursor = conn.execute(f"INSERT INTO memories ({names}) VALUES ({marks})", fields)
    return int(cursor.lastrowid)


def all_memories(include_archived: bool = False) -> list[MemoryRecord]:
    sql = "SELECT * FROM memories" + ("" if include_archived else " WHERE archived = 0")
    with closing(_connect()) as conn:
        rows = conn.execute(sql + " ORDER BY id").fetchall()
    return [MemoryRecord.model_validate(dict(row)) for row in rows]


def count() -> int:
    with closing(_connect()) as conn:
        return int(conn.execute("SELECT COUNT(*) FROM memories WHERE archived = 0").fetchone()[0])


def archive(memory_ids: list[int]) -> int:
    if not memory_ids:
        return 0
    marks = ", ".join("?" for _ in memory_ids)
    with closing(_connect()) as conn, conn:
        cursor = conn.execute(f"UPDATE memories SET archived = 1 WHERE id IN ({marks})", memory_ids)
    return cursor.rowcount
