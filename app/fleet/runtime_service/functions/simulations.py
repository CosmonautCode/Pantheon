"""Simulations as folders (plan 16). Each simulation has its own world, villagers (a copy of the
roster), settings and saves in ``data/simulations/<id>/``, with a ``meta.json`` (name, map,
seed, created, last played, day reached). One simulation is open at a time.
"""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from app.config import Settings
from app.fleet.registry_service import get_registry_manager
from app.fleet.runtime_service.functions import cast
from app.foundation.common_service import village_time
from app.foundation.database_service import get_database_manager
from app.foundation.database_service.functions import sqlite, world_db
from app.foundation.database_service.repositories import world_state
from app.foundation.sim_settings_service import get_sim_settings_manager

__all__ = [
    "LEGACY", "close", "create", "current", "delete", "folder_settings", "list_all", "meta",
    "job", "set_job", "start_job", "set_open", "touch", "wipe_legacy",
]  # fmt: skip

LEGACY = ("world.db", "world.db-wal", "world.db-shm", "agents", "saves")  # the old single world
_open: dict[str, Any] = {"id": None, "settings": None}
# Opening or creating takes several seconds (every villager's stores and the local models), so
# it runs in the background and the menu shows its progress (plan 16).
_job: dict[str, Any] = {"state": "idle", "action": None, "id": None, "error": None}


def job() -> dict[str, Any]:
    return dict(_job)


def set_job(**fields: Any) -> None:
    _job.update(fields)


_tasks: set[asyncio.Task] = set()  # keeps a background job alive until it finishes


def start_job(action: str, work: Callable[[], Awaitable[dict[str, Any]]]) -> bool:
    if _job["state"] == "running":
        return False
    set_job(state="running", action=action, id=None, error=None)

    async def run() -> None:
        try:
            found = await work()
            set_job(state="done", id=found["id"])
        except (KeyError, ValueError, OSError, RuntimeError) as err:
            set_job(state="failed", error=str(err))

    task = asyncio.create_task(run())
    _tasks.add(task)
    task.add_done_callback(_tasks.discard)
    return True


def _clean(name: str) -> str:
    found = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip())[:32].strip("-").lower()
    if not found:
        raise ValueError("give the simulation a name")
    return found


def folder_settings(settings: Settings, sim_id: str) -> Settings:
    """Settings whose data folder is the simulation's own (the app's data stays put)."""
    root = settings.APP_DATA_DIR or settings.DATA_DIR
    return settings.model_copy(update={"DATA_DIR": root / "simulations" / sim_id,
                                       "APP_DATA_DIR": root})  # fmt: skip


def meta(settings: Settings, sim_id: str) -> dict[str, Any]:
    path = settings.SIMS_DIR / sim_id / "meta.json"
    if not path.exists():
        raise KeyError(f"no simulation {sim_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def _write_meta(settings: Settings, sim_id: str, found: dict[str, Any]) -> None:
    (settings.SIMS_DIR / sim_id / "meta.json").write_text(json.dumps(found), encoding="utf-8")


def list_all(settings: Settings) -> list[dict[str, Any]]:
    root = settings.SIMS_DIR
    found = [json.loads(p.read_text(encoding="utf-8")) for p in root.glob("*/meta.json")]
    return sorted(found, key=lambda m: m.get("last_played", m["created"]), reverse=True)


def current() -> tuple[str | None, Settings | None]:
    return _open["id"], _open["settings"]


def create(settings: Settings, name: str, map_key: str, seed: int, values: dict[str, Any],
           villagers: list[str] | None,
           **more: Any) -> tuple[str, Settings, str]:  # fmt: skip
    """Make the folder, store the chosen settings, roster and a copy of the map. Opening it
    populates the world. ``more`` goes into its meta. Returns the id, the folder's settings and the
    world's map key."""
    sim_id = f"{_clean(name)}-{int(time.time())}"
    own = folder_settings(settings, sim_id)
    own.DATA_DIR.mkdir(parents=True, exist_ok=True)
    get_database_manager().open_world(own.WORLD_PATH)
    get_sim_settings_manager().set_values(values)
    get_registry_manager().open(own.REGISTRY_PATH)  # a copy of the roster for this simulation
    world_map = cast.prepare(settings, own, sim_id, map_key, villagers)
    now = int(time.time())
    _write_meta(own, sim_id, {"id": sim_id, "name": name.strip(), "map": map_key, "seed": seed,
                              "created": now, "last_played": now, "day": 1, **more})  # fmt: skip
    return sim_id, own, world_map


def set_open(sim_id: str | None, own: Settings | None) -> None:
    _open.update(id=sim_id, settings=own)


def touch() -> None:
    """Record when the open simulation was last played and how far it got."""
    sim_id, own = current()
    if not sim_id or own is None:
        return
    found = meta(own, sim_id)
    found.update(last_played=int(time.time()),
                 day=village_time.day_of(world_state.get_int("round", 0)))  # fmt: skip
    ending = json.loads(world_state.get("ending") or "null")  # doc 34: an ended world
    found["ended_day"] = ending["day"] if ending else None
    _write_meta(own, sim_id, found)


def close() -> None:
    touch()
    world_db.reset()
    set_open(None, None)


def delete(settings: Settings, sim_id: str) -> None:
    if sim_id not in {m["id"] for m in list_all(settings)}:  # also keeps any path out of here
        return
    if current()[0] == sim_id:
        close()
    sqlite.close_all()  # nothing of it may stay open: Windows would keep the files
    shutil.rmtree(settings.SIMS_DIR / sim_id, ignore_errors=True)


def wipe_legacy(settings: Settings) -> list[str]:
    """Decision P6: the old single world (before simulations were folders) is removed."""
    removed = []
    for name in LEGACY:
        path: Path = settings.DATA_DIR / name
        if path.is_dir():
            shutil.rmtree(path, ignore_errors=True)
            removed.append(name)
        elif path.exists():
            path.unlink(missing_ok=True)
            removed.append(name)
    return removed
