"""Save, load and start simulations. A simulation is ``world.db`` plus each agent's
``agent.db`` and ``memory_store.db``; the registry (villagers, key) is shared by all.

Saves live in ``DATA_DIR/saves/<name>/``. Files are copied with SQLite's backup API, so a
save is consistent even while the server runs. Loading and starting stop the clock first.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import time
from contextlib import closing
from pathlib import Path

from app.config import Settings
from app.foundation.common_service import village_time
from app.foundation.database_service.functions import sqlite as db_sqlite
from app.foundation.database_service.repositories import world_state

__all__ = ["delete_world", "list_saves", "restore", "save", "save_dir"]

_FILES = ("agent.db", "memory_store.db")


def save_dir(settings: Settings) -> Path:
    return settings.DATA_DIR / "saves"


def _clean(name: str) -> str:
    found = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip())[:40].strip("-")
    if not found:
        raise ValueError("give the save a name")
    return found


def _copy(src: Path, dst: Path) -> None:
    if not src.exists():
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(src))) as a, closing(sqlite3.connect(str(dst))) as b:
        a.backup(b)


def _pairs(settings: Settings, folder: Path) -> list[tuple[Path, Path]]:
    pairs = [(settings.WORLD_PATH, folder / "world.db")]
    agents_dir = settings.DATA_DIR / "agents"
    for live in sorted(agents_dir.glob("*/*.db")) if agents_dir.exists() else []:
        if live.name in _FILES:
            pairs.append((live, folder / "agents" / live.parent.name / live.name))
    return pairs


def save(settings: Settings, name: str) -> dict:
    folder = save_dir(settings) / _clean(name)
    if folder.exists():
        shutil.rmtree(folder)
    for live, kept in _pairs(settings, folder):
        _copy(live, kept)
    round_no = world_state.get_int("round", 0)
    meta = {
        "name": folder.name,
        "saved_at": int(time.time()),
        "round": round_no,
        "time": village_time.label(round_no),
        "map": world_state.get("map") or "halden",
    }
    (folder / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return meta


def list_saves(settings: Settings) -> list[dict]:
    root = save_dir(settings)
    found = []
    for meta in sorted(root.glob("*/meta.json")) if root.exists() else []:
        found.append(json.loads(meta.read_text(encoding="utf-8")))
    return sorted(found, key=lambda m: m["saved_at"], reverse=True)


def delete_world(settings: Settings) -> None:
    """Remove the live world and every agent's stores (the registry stays)."""
    db_sqlite.close_all()  # kept-open connections would lock the files on Windows
    for path in (settings.WORLD_PATH, *settings.DATA_DIR.glob("world.db-*")):
        path.unlink(missing_ok=True)
    shutil.rmtree(settings.DATA_DIR / "agents", ignore_errors=True)


def restore(settings: Settings, name: str) -> dict:
    folder = save_dir(settings) / _clean(name)
    meta_file = folder / "meta.json"
    if not meta_file.exists():
        raise ValueError(f"no save called {name}")
    delete_world(settings)
    _copy(folder / "world.db", settings.WORLD_PATH)
    for kept in sorted((folder / "agents").glob("*/*.db")):
        _copy(kept, settings.DATA_DIR / "agents" / kept.parent.name / kept.name)
    return json.loads(meta_file.read_text(encoding="utf-8"))
