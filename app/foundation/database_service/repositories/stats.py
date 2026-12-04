"""Counts for the metrics: rows per status in the tables that have one."""

from __future__ import annotations

from collections import Counter

from app.foundation.database_service.functions import world_db
from app.foundation.database_service.repositories.rows import dumps, loads

__all__ = ["save_snapshot", "snapshots", "status_counts"]

_TABLES = {"promises", "loans", "jobs", "complaints", "proposals", "offers", "projects"}


def status_counts(table: str) -> Counter[str]:
    if table not in _TABLES:
        raise ValueError(table)
    with world_db.connect() as conn:
        rows = conn.execute(f"SELECT status, COUNT(*) AS n FROM {table} GROUP BY status")
        return Counter({r["status"]: r["n"] for r in rows.fetchall()})


def save_snapshot(round_no: int, data: dict) -> None:
    with world_db.write() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO metric_snapshots (round, data) VALUES (?, ?)",
            (round_no, dumps(data)),
        )


def snapshots(limit: int = 500) -> list[dict]:
    with world_db.connect() as conn:
        rows = conn.execute(
            "SELECT round, data FROM metric_snapshots ORDER BY round DESC LIMIT ?", (limit,)
        ).fetchall()
    return [{"round": r["round"], **loads(r["data"], {})} for r in reversed(rows)]
