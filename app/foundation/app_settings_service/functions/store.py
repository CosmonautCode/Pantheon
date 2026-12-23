"""``app.db``: settings that belong to the app, not to a simulation (plan 16, decision P1):
the model and its keys, pacing and the last simulation opened."""

from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from pathlib import Path
from typing import Any

__all__ = ["DEFAULTS", "configure", "get", "path", "set_values"]

DEFAULTS: dict[str, Any] = {
    "llm_base_url": "https://integrate.api.nvidia.com/v1",
    "llm_model": "nvidia/nemotron-3-ultra-550b-a55b",
    "llm_rpm": 30,  # requests a minute, per key
    "llm_concurrency": 4,
    "llm_backoff_seconds": 20.0,
    "llm_max_backoff_seconds": 40.0,
    "llm_timeout_seconds": 180.0,
    "last_simulation": None,
    "nvidia_keys": [],  # encrypted; read through the service, never returned in full
    # Plan 41: the online provider (a preset id), the other providers' keys (encrypted, by
    # preset) and each provider's own address, model and pace, kept while another is in use.
    "llm_provider": "nvidia",
    "provider_keys": {},
    "provider_setup": {},
    # The AI page (plan 28): the provider, the local model in use and the Hybrid breaker.
    "ai_provider": "nvidia",  # nvidia | local | hybrid
    "local_model": None,  # an id in models/manifest.json
    "local_thinking": False,  # let a thinking model think first: much slower (plan 29)
    "ai_tour_done": False,  # the AI page walks a new player round it once (plan 30)
    "hybrid_fail_limit": 4,
    "hybrid_window_seconds": 120,
    "hybrid_cooloff_seconds": 300,
}
_path: list[Path | None] = [None]


def configure(db_path: Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    _path[0] = db_path
    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS app_settings (key TEXT PRIMARY KEY, value TEXT)")


def path() -> Path:
    if _path[0] is None:
        raise RuntimeError("app.db is not configured")
    return _path[0]


def get() -> dict[str, Any]:
    with closing(sqlite3.connect(path())) as conn:
        rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
    saved = {key: json.loads(value) for key, value in rows}
    return {**DEFAULTS, **{k: v for k, v in saved.items() if k in DEFAULTS}}


def set_values(values: dict[str, Any]) -> None:
    unknown = set(values) - set(DEFAULTS)
    if unknown:
        raise KeyError(f"no such app settings: {', '.join(sorted(unknown))}")
    with closing(sqlite3.connect(path())) as conn, conn:
        conn.executemany(
            "INSERT INTO app_settings (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            [(k, json.dumps(v)) for k, v in values.items()],
        )
