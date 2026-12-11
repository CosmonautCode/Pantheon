"""The installed models: ``models/manifest.json`` in the app's data folder (plan 28).

A downloaded model's file is in ``models/``. A model added from a file elsewhere on the
computer stays where it is: the manifest keeps its path, and Remove only forgets it.

Module-level state: the models folder.
"""

from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import Any

from app.agent.local_model_service.errors import ModelNotInstalled

__all__ = ["add", "configure", "folder", "get", "installed", "path_of", "remove", "set_bench",
           "slug"]  # fmt: skip

_folder: list[Path | None] = [None]


def configure(models_folder: Path) -> None:
    models_folder.mkdir(parents=True, exist_ok=True)
    _folder[0] = models_folder


def folder() -> Path:
    if _folder[0] is None:
        raise RuntimeError("the models folder is not configured")
    return _folder[0]


def slug(name: str) -> str:
    stem = re.sub(r"\.gguf$", "", name.strip(), flags=re.I)
    return re.sub(r"[^a-z0-9.]+", "-", stem.lower()).strip("-") or "model"


def _manifest() -> Path:
    return folder() / "manifest.json"


def _load() -> dict[str, dict[str, Any]]:
    try:
        return json.loads(_manifest().read_text(encoding="utf-8"))["models"]
    except (OSError, ValueError, KeyError):
        return {}


def _save(models: dict[str, dict[str, Any]]) -> None:
    tmp = _manifest().with_suffix(".tmp")
    tmp.write_text(json.dumps({"models": models}, indent=2), encoding="utf-8")
    tmp.replace(_manifest())


def path_of(entry: dict[str, Any]) -> Path:
    path = Path(entry["file"])
    return path if path.is_absolute() else folder() / path


def installed() -> list[dict[str, Any]]:
    """Installed models whose file is still there."""
    return [m for m in _load().values() if path_of(m).is_file()]


def get(model_id: str) -> dict[str, Any]:
    entry = _load().get(model_id)
    if entry is None or not path_of(entry).is_file():
        raise ModelNotInstalled(f"no installed model {model_id}")
    return entry


def add(entry: dict[str, Any]) -> dict[str, Any]:
    models = _load()
    entry = {**entry, "added_at": int(time.time())}
    models[entry["id"]] = entry
    _save(models)
    return entry


def remove(model_id: str) -> None:
    """Forget the model. A file in ``models/`` is deleted. A file elsewhere is kept."""
    models = _load()
    entry = models.pop(model_id, None)
    if entry is None:
        raise ModelNotInstalled(f"no installed model {model_id}")
    path = path_of(entry)
    if path.parent == folder() and path.is_file():
        path.unlink()
    _save(models)


def set_bench(model_id: str, bench: dict[str, Any]) -> None:
    models = _load()
    if model_id not in models:
        raise ModelNotInstalled(f"no installed model {model_id}")
    models[model_id]["bench"] = bench
    _save(models)
