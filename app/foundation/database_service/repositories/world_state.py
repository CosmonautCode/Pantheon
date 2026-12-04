"""Key-value state of the world: round, seed, weather, speed, paused."""

from __future__ import annotations

from app.foundation.database_service.functions import world_db

__all__ = ["get", "get_int", "set_value"]


def get(key: str, default: str | None = None) -> str | None:
    with world_db.connect() as conn:
        row = conn.execute("SELECT value FROM world_state WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def get_int(key: str, default: int = 0) -> int:
    value = get(key)
    return int(value) if value is not None else default


def set_value(key: str, value: object) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT INTO world_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, str(value)),
        )
