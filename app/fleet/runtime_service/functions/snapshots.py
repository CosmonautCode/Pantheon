"""Rewind and branch (plan 39, feature 17). Each village night the whole world is kept: the world,
its settings, its map and every villager's mind. The long texts of old turns are most of a save, so
a snapshot leaves them out: the simulation itself keeps every word, and a branch takes them back
from there.

A branch is a new simulation that starts from a snapshot and remembers where it came from. The one
it came from is only read.

Files: ``<simulation>/snapshots/<round>/`` with the same names as the simulation's own.
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from typing import Any

from app.config import Settings
from app.fleet.runtime_service.functions import simulations
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events
from app.sim.narrator_service import get_narrator_manager

__all__ = ["HOUR", "branch", "describe", "due", "list_days", "pin", "take"]

HOUR = 4  # the village hour each snapshot starts at: after the night's diaries
KEEP_DAYS = 7  # every day of the last week, then one a week, and the ones you pin
_WHOLE_TURNS = 8  # the newest turns of each villager keep their texts: they are in the next prompt
_TEXTS = ("instructions", "layers", "history_json")
_DBS = ("agent.db", "memory_store.db")


def _root(own: Settings) -> Path:
    return own.DATA_DIR / "snapshots"


def due(round_no: int) -> bool:
    """Whether the hour about to be played is the one to keep."""
    return village_time.hour_of(round_no) == HOUR


def _copy(src: Path, dst: Path) -> None:
    """SQLite's own backup: consistent while the world is open."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(str(src))) as a, closing(sqlite3.connect(str(dst))) as b:
        a.backup(b)


def _lighten(agent_db: Path) -> None:
    """Leave out the long texts of all but the newest turns."""
    sets = ", ".join(f"{name} = NULL" for name in _TEXTS)
    with closing(sqlite3.connect(str(agent_db), isolation_level=None)) as conn:
        conn.execute(
            f"UPDATE turns SET {sets} WHERE id NOT IN "
            "(SELECT id FROM turns ORDER BY id DESC LIMIT ?)", (_WHOLE_TURNS,),
        )
        conn.execute("VACUUM")


def describe(round_no: int) -> dict[str, Any]:
    """What the timeline shows of the day behind a snapshot. Reads the open world."""
    big = [e for e in events.since(round_no - 24, get_narrator_manager().news_kinds())
           if e["round"] < round_no]  # fmt: skip
    return {"round": round_no, "day": village_time.day_of(round_no),
            "time": village_time.label(round_no), "pinned": False, "taken_at": int(time.time()),
            "moments": [e["text"] for e in big[-4:]]}  # fmt: skip


def take(own: Settings, meta: dict[str, Any]) -> Path:
    """Keep the world as it is at the start of hour ``meta["round"]``. Safe in a worker thread: it
    opens its own connections. A copy that breaks off leaves no half snapshot behind."""
    final = _root(own) / f"{meta['round']:06d}"
    work = final.with_name(f"{final.name}.part")
    shutil.rmtree(work, ignore_errors=True)
    _copy(own.WORLD_PATH, work / "world.db")
    _copy(own.REGISTRY_PATH, work / "registry.db")
    if (own.DATA_DIR / "map.json").is_file():
        shutil.copyfile(own.DATA_DIR / "map.json", work / "map.json")
    for folder in sorted((own.DATA_DIR / "agents").glob("*")):
        for name in _DBS:
            if (folder / name).is_file():
                _copy(folder / name, work / "agents" / folder.name / name)
        if (work / "agents" / folder.name / "agent.db").is_file():
            _lighten(work / "agents" / folder.name / "agent.db")
    (work / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    shutil.rmtree(final, ignore_errors=True)
    work.rename(final)
    _thin(own, meta["day"])
    return final


def _metas(own: Settings) -> list[dict[str, Any]]:
    found = [json.loads(p.read_text(encoding="utf-8")) for p in _root(own).glob("*/meta.json")
             if p.parent.name.isdigit()]  # fmt: skip
    return sorted(found, key=lambda m: m["round"])


def _thin(own: Settings, today: int) -> None:
    """Older than a week: the first of each week stays, and what is pinned."""
    weeks: set[int] = set()
    for meta in _metas(own):
        week = (meta["day"] - 1) // 7
        first = week not in weeks
        weeks.add(week)
        if meta["pinned"] or first or meta["day"] > today - KEEP_DAYS:
            continue
        shutil.rmtree(_root(own) / f"{meta['round']:06d}", ignore_errors=True)


def list_days(settings: Settings, sim_id: str) -> list[dict[str, Any]]:
    """The snapshots of a simulation, oldest first. Raises ``KeyError`` for an unknown one."""
    simulations.meta(settings, sim_id)
    return _metas(simulations.folder_settings(settings, sim_id))


def _folder(settings: Settings, sim_id: str, round_no: int) -> Path:
    simulations.meta(settings, sim_id)
    found = _root(simulations.folder_settings(settings, sim_id)) / f"{round_no:06d}"
    if not (found / "meta.json").is_file():
        raise KeyError(f"no snapshot of hour {round_no}")
    return found


def pin(settings: Settings, sim_id: str, round_no: int, pinned: bool) -> dict[str, Any]:
    """A pinned snapshot is never thinned out."""
    path = _folder(settings, sim_id, round_no) / "meta.json"
    meta = {**json.loads(path.read_text(encoding="utf-8")), "pinned": pinned}
    path.write_text(json.dumps(meta), encoding="utf-8")
    return meta


def _refill(agent_db: Path, parent: Path) -> None:
    """Take the texts of the old turns back from the simulation it came from. A turn is the same
    one when its number and its starting moment are."""
    if not parent.is_file():
        return
    sets = ", ".join(f"{name} = (SELECT p.{name} FROM parent.turns p WHERE p.id = turns.id)"
                     for name in _TEXTS)  # fmt: skip
    with closing(sqlite3.connect(str(agent_db), isolation_level=None, uri=True)) as conn:
        conn.execute("ATTACH DATABASE ? AS parent", (f"{parent.as_uri()}?mode=ro",))
        conn.execute(
            f"UPDATE turns SET {sets} WHERE instructions IS NULL AND EXISTS (SELECT 1 FROM "
            "parent.turns p WHERE p.id = turns.id AND p.started_ms = turns.started_ms)"
        )


def branch(settings: Settings, sim_id: str, round_no: int, name: str) -> dict[str, Any]:
    """A new simulation from the snapshot of hour ``round_no``. Returns its meta."""
    source, parent = _folder(settings, sim_id, round_no), simulations.meta(settings, sim_id)
    clean = re.sub(r"[^a-zA-Z0-9_-]+", "-", name.strip())[:32].strip("-").lower()
    if not clean:
        raise ValueError("give the branch a name")
    new_id, number = f"{clean}-{int(time.time())}", 1
    while (settings.SIMS_DIR / new_id).exists():  # two branches in one second
        number += 1
        new_id = f"{clean}-{int(time.time())}-{number}"
    own = simulations.folder_settings(settings, new_id)
    shutil.copytree(source, own.DATA_DIR)
    came_from = simulations.folder_settings(settings, sim_id).DATA_DIR / "agents"
    for agent_db in sorted((own.DATA_DIR / "agents").glob("*/agent.db")):
        _refill(agent_db, came_from / agent_db.parent.name / "agent.db")
    snap = json.loads((source / "meta.json").read_text(encoding="utf-8"))
    meta = {**parent, "id": new_id, "name": name.strip(), "created": int(time.time()),
            "last_played": int(time.time()), "day": snap["day"], "ended_day": None,
            "parent": {"id": sim_id, "name": parent["name"], "round": round_no,
                       "day": snap["day"]}}  # fmt: skip
    (own.DATA_DIR / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return meta

