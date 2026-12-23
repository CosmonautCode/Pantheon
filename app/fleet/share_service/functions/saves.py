"""A whole simulation as one file (``.pantheon``, a zip). Only the files a simulation is made of go
in or come out: its world, its roster, its map, its meta and each villager's two stores. Its kept
nights, saves and backups stay at home. A file from someone else is shown first, then added as a new
simulation; it can hold no code, and no keys (those live in app.db, which never goes in)."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import tempfile
import time
import zipfile
from contextlib import closing
from pathlib import Path
from typing import Any

from app.config import APP_VERSION, Settings
from app.fleet.share_service.errors import ShareError

__all__ = ["MAX_BYTES", "export", "inspect", "install"]

MAX_BYTES = 4_000_000_000
_ROOT = ("world.db", "registry.db", "map.json", "meta.json")
_AGENT = re.compile(r"^agents/[a-z][a-z0-9_]{0,31}/(agent\.db|memory_store\.db)$")
_HEAD = "pantheon.json"


def _wanted(name: str) -> bool:
    return name in _ROOT or bool(_AGENT.match(name))


def _copy_db(source: Path, target: Path) -> None:
    """SQLite's own copy: a database in use, its write-ahead log included."""
    target.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(source)) as a, closing(sqlite3.connect(target)) as b:
        a.backup(b)


def export(folder: Path, meta: dict[str, Any], target: Path) -> Path:
    """Write the simulation in ``folder`` to ``target``."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        for path in folder.rglob("*"):
            name = path.relative_to(folder).as_posix()
            if not path.is_file() or not _wanted(name):
                continue
            if path.suffix == ".db":
                _copy_db(path, work / name)
            else:
                (work / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, work / name)
        head = {"pantheon": "save", "version": APP_VERSION, "name": meta.get("name"),
                "map": meta.get("map"), "day": meta.get("day"),
                "villagers": sorted(p.name for p in (work / "agents").glob("*"))}  # fmt: skip
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as box:
            box.writestr(_HEAD, json.dumps(head))
            for path in sorted(work.rglob("*")):
                if path.is_file():
                    box.write(path, path.relative_to(work).as_posix())
    return target


def inspect(source: Path) -> dict[str, Any]:
    """What the file holds, read without opening any database in it. Raises ``ShareError``."""
    try:
        with zipfile.ZipFile(source) as box:
            names = box.namelist()
            head = json.loads(box.read(_HEAD)) if _HEAD in names else {}
            size = sum(i.file_size for i in box.infolist())
    except (zipfile.BadZipFile, KeyError, json.JSONDecodeError, OSError) as err:
        raise ShareError("That is not a Pantheon save file.") from err
    strange = [n for n in names if n != _HEAD and not n.endswith("/") and not _wanted(n)]
    if head.get("pantheon") != "save" or "world.db" not in names or strange:
        raise ShareError("That is not a Pantheon save file, or it holds files a save never has.")
    if size > MAX_BYTES:
        raise ShareError("That save is too big to open.")
    return {"name": str(head.get("name") or "A shared world")[:40], "map": head.get("map"),
            "day": head.get("day"), "villagers": list(head.get("villagers") or [])[:60],
            "version": head.get("version"), "megabytes": round(size / 1e6)}  # fmt: skip


def _check(folder: Path) -> None:
    for db in folder.rglob("*.db"):
        with closing(sqlite3.connect(db)) as conn:
            if conn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ShareError(f"{db.name} in that save is damaged.")


def install(settings: Settings, source: Path, name: str) -> dict[str, Any]:
    """Add the file as a new simulation. Returns its meta. Raises ``ShareError``."""
    found = inspect(source)
    clean = re.sub(r"[^a-z0-9-]+", "-", name.lower()).strip("-")[:24] or "shared"
    sim_id = f"{clean}-{int(time.time())}"
    folder = settings.SIMS_DIR / sim_id
    folder.mkdir(parents=True)
    try:
        with zipfile.ZipFile(source) as box:
            for info in box.infolist():
                if _wanted(info.filename):  # names were checked: nothing can leave the folder
                    box.extract(info, folder)
        _check(folder)
        kept = folder / "meta.json"
        meta = json.loads(kept.read_text("utf-8")) if kept.is_file() else {}
        meta.update(id=sim_id, name=name.strip()[:40] or found["name"], created=int(time.time()),
                    last_played=int(time.time()), shared=True)  # fmt: skip
        meta.setdefault("map", found["map"] or "lemnos")
        meta.setdefault("day", found["day"] or 1)
        meta.pop("lab", None)
        meta.pop("parent", None)
        (folder / "meta.json").write_text(json.dumps(meta), "utf-8")
    except (ShareError, OSError, zipfile.BadZipFile, sqlite3.DatabaseError) as err:
        shutil.rmtree(folder, ignore_errors=True)
        raise ShareError(str(err) if isinstance(err, ShareError) else "That save could not be "
                         "opened.") from err  # fmt: skip
    return meta
