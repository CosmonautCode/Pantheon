"""Your maps in the library (plan 18): read, write and delete their files. The map domain
turns them into playable maps; the built-in maps are never written here."""

from __future__ import annotations

from pathlib import Path

from pydantic import ValidationError

from app.fleet.library_service.functions import files
from app.world.map_service import MapData

__all__ = ["copy_key", "delete", "folder", "read_all", "read_one", "snapshot", "write"]


def folder(root: Path) -> Path:
    return root / "maps"


def read_all(root: Path) -> list[MapData]:
    found = []
    for raw in files.read_all(folder(root)):
        try:
            found.append(MapData.model_validate({**raw, "builtin": False}))
        except ValidationError as err:
            files.log.warning("skipping map %s: %s", raw.get("key"), err)
    return found


def read_one(root: Path, key: str) -> MapData | None:
    return next((m for m in read_all(root) if m.key == key), None)


def write(root: Path, data: MapData) -> None:
    files.write(folder(root), data.key, data.model_dump(mode="json"))


def delete(root: Path, key: str) -> bool:
    return files.remove(folder(root), key)


def copy_key(label: str, taken: set[str]) -> str:
    """A free key for a copy, made from its label."""
    return files.unique(files.slug(label), taken)


def snapshot(data: MapData, sim_id: str) -> MapData:
    """The simulation's own copy of a map: later edits to the map do not reach it."""
    return data.model_copy(update={"key": f"{data.key}@{sim_id.lower()}", "builtin": False})
