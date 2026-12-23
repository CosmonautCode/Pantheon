"""Forward-only, checksummed, transactional schema migrations (copied from HyenaBot).

Each migration file and its ``schema_migrations`` row commit in ONE transaction. Two targets
use it: ``migrations/world`` for ``world.db`` and ``migrations/agent`` for each ``agent.db``.
"""

from __future__ import annotations

import hashlib
import re
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from app.foundation.common_service.clock import now_ms
from app.foundation.database_service.errors import DatabaseError, MigrationError
from app.foundation.database_service.functions import sqlite

__all__ = ["AGENT_DIR", "WORLD_DIR", "apply", "backup", "checksum", "split_statements"]

_ROOT = Path(__file__).resolve().parent.parent / "migrations"
WORLD_DIR, AGENT_DIR = _ROOT / "world", _ROOT / "agent"
_FILE_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")
_LEDGER_SQL = (
    "CREATE TABLE IF NOT EXISTS schema_migrations ("
    "version TEXT PRIMARY KEY, name TEXT NOT NULL, checksum TEXT NOT NULL, "
    "applied_at INTEGER NOT NULL)"
)


@dataclass(frozen=True)
class _Migration:
    version: str
    name: str
    sql: str
    checksum: str


def checksum(sql: str) -> str:
    """SHA-256 of the SQL with line endings normalised (git may rewrite CRLF)."""
    return hashlib.sha256(sql.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def split_statements(sql: str) -> list[str]:
    statements: list[str] = []
    buffer = ""
    for line in sql.splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            statements.append(buffer.strip())
            buffer = ""
    leftover = [ln for ln in buffer.splitlines() if ln.strip() and not ln.strip().startswith("--")]
    if leftover:
        raise MigrationError(f"incomplete SQL statement: {buffer.strip()[:80]}")
    return statements


def _load(folder: Path) -> list[_Migration]:
    found: list[_Migration] = []
    for file in sorted(folder.glob("*.sql")):
        match = _FILE_NAME.match(file.name)
        if match is None:
            raise MigrationError(f"bad migration file name: {file.name}")
        sql = file.read_text(encoding="utf-8")
        found.append(_Migration(match.group(1), file.name, sql, checksum(sql)))
    return found


def _applied(db: Path) -> dict[str, str]:
    with sqlite.connect(db) as conn:
        conn.execute(_LEDGER_SQL)
        rows = conn.execute("SELECT version, checksum FROM schema_migrations").fetchall()
    return {row["version"]: row["checksum"] for row in rows}


def _verify(known: list[_Migration], applied: dict[str, str]) -> None:
    by_version = {m.version: m for m in known}
    for version, stored in applied.items():
        migration = by_version.get(version)
        if migration is None:
            raise MigrationError(f"applied migration {version} has no file")
        if migration.checksum != stored:
            raise MigrationError(f"applied migration {migration.name} was changed on disk")


def _apply_one(db: Path, migration: _Migration) -> None:
    try:
        with sqlite.write(db) as conn:
            for statement in split_statements(migration.sql):
                conn.execute(statement)
            conn.execute(
                "INSERT INTO schema_migrations (version, name, checksum, applied_at) "
                "VALUES (?, ?, ?, ?)",
                (migration.version, migration.name, migration.checksum, now_ms()),
            )
    except DatabaseError as err:
        raise MigrationError(f"migration {migration.name} failed: {err}") from err


def backup(db: Path) -> Path:
    """A copy of ``db`` as it is now, beside it as ``<name>.backup`` (plan 39, feature 20).
    SQLite's own backup copies a database that is open, its write-ahead log included."""
    target = db.with_name(db.name + ".backup")
    with closing(sqlite3.connect(db)) as source, closing(sqlite3.connect(target)) as copy:
        source.backup(copy)
    return target


def apply(db: Path, folder: Path) -> list[str]:
    """Apply the pending migrations in ``folder`` to ``db``. Returns their versions."""
    known = _load(folder)
    applied = _applied(db)
    _verify(known, applied)
    pending = [m for m in known if m.version not in applied]
    if pending and applied:  # an existing save is about to change: keep a copy first
        backup(db)
    for migration in pending:
        _apply_one(db, migration)
    return [m.version for m in pending]
