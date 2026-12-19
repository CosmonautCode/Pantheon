"""What the player has done across every world (plan 39): the best result of each scenario and the
achievements, in ``app.db`` beside the app's settings."""

from __future__ import annotations

import json
import sqlite3
import time
from contextlib import closing
from typing import Any

from app.foundation.app_settings_service.functions import store

__all__ = ["achieve", "achieved", "best_scores", "record_score"]

_TABLE = ("CREATE TABLE IF NOT EXISTS honours (kind TEXT, key TEXT, value TEXT, at INTEGER, "
          "PRIMARY KEY (kind, key))")  # fmt: skip


def _read(kind: str) -> dict[str, dict[str, Any]]:
    with closing(sqlite3.connect(store.path())) as conn, conn:
        conn.execute(_TABLE)
        rows = conn.execute("SELECT key, value, at FROM honours WHERE kind = ?", (kind,)).fetchall()
    return {key: {**json.loads(value), "at": at} for key, value, at in rows}


def _write(kind: str, key: str, value: dict[str, Any]) -> None:
    with closing(sqlite3.connect(store.path())) as conn, conn:
        conn.execute(_TABLE)
        conn.execute("INSERT OR REPLACE INTO honours VALUES (?, ?, ?, ?)",
                     (kind, key, json.dumps(value), int(time.time())))  # fmt: skip


def best_scores() -> dict[str, dict[str, Any]]:
    return _read("score")


def record_score(scenario: str, score: int, medal: str | None) -> None:
    """Keep the best try; a win always beats a loss."""
    before = best_scores().get(scenario, {"score": -1, "medal": None, "tries": 0})
    best = {"score": before["score"], "medal": before["medal"]}
    if (medal is not None, score) > (before["medal"] is not None, before["score"]):
        best = {"score": score, "medal": medal}
    _write("score", scenario, {**best, "tries": before["tries"] + 1})


def achieved() -> dict[str, dict[str, Any]]:
    return _read("achievement")


def achieve(key: str, where: str) -> bool:
    if key in achieved():
        return False
    _write("achievement", key, {"where": where})
    return True
