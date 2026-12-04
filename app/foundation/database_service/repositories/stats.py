"""Counts for the metrics: rows per status in the tables that have one."""

from __future__ import annotations

from collections import Counter

from app.foundation.database_service.functions import world_db

__all__ = ["status_counts"]

_TABLES = {"promises", "loans", "jobs", "complaints", "proposals", "offers", "projects"}


def status_counts(table: str) -> Counter[str]:
    if table not in _TABLES:
        raise ValueError(table)
    with world_db.connect() as conn:
        rows = conn.execute(f"SELECT status, COUNT(*) AS n FROM {table} GROUP BY status")
        return Counter({r["status"]: r["n"] for r in rows.fetchall()})
