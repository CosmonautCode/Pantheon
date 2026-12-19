"""The experiments on disk: ``lab/<id>/spec.json`` and one ``<arm>-<run>.json`` for each world, with
how far it got. The worlds themselves are ordinary simulations that name their lab in their meta.
"""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path
from typing import Any

from app.config import APP_VERSION, Settings
from app.fleet.lab_service.models import LabSpec

__all__ = ["add", "all_ids", "delete", "folder", "jobs", "meta", "read_job", "spec", "write_job"]


def _root(settings: Settings) -> Path:
    return settings.SIMS_DIR.parent / "lab"


def all_ids(settings: Settings) -> list[str]:
    found = [p.parent for p in _root(settings).glob("*/spec.json")]
    return [p.name for p in sorted(found, key=lambda p: (p / "spec.json").stat().st_mtime,
                                   reverse=True)]  # fmt: skip


def folder(settings: Settings, lab_id: str) -> Path:
    """Raises ``KeyError`` for an unknown experiment (which also keeps any path out of here)."""
    if lab_id not in all_ids(settings):
        raise KeyError(f"no experiment {lab_id}")
    return _root(settings) / lab_id


def meta(settings: Settings, lab_id: str) -> dict[str, Any]:
    return json.loads((folder(settings, lab_id) / "spec.json").read_text("utf-8"))


def spec(settings: Settings, lab_id: str) -> LabSpec:
    return LabSpec.model_validate(meta(settings, lab_id)["spec"])


def add(settings: Settings, wanted: LabSpec, values: list[dict[str, Any]]) -> str:
    """Keep the experiment and a job for each world. ``values``: each side's full settings. The
    runs go round the sides, so stopping early leaves them even."""
    name = re.sub(r"[^a-z0-9]+", "-", wanted.name.lower()).strip("-")[:24] or "lab"
    lab_id = f"{name}-{int(time.time())}"
    root = _root(settings) / lab_id
    root.mkdir(parents=True)
    found = {"id": lab_id, "version": APP_VERSION, "created": int(time.time()),
             "spec": wanted.model_dump(mode="json")}  # fmt: skip
    for run in range(wanted.runs):
        for n, arm in enumerate(wanted.arms):
            job = {"lab": lab_id, "arm": n, "run": run, "name": f"{arm.label} {run + 1}"[:40],
                   "map": arm.map, "model": arm.model, "seed": wanted.seed + run,
                   "values": values[n], "villagers": wanted.villagers, "days": wanted.days,
                   "sim_id": None, "round": 0, "state": "waiting", "error": None}  # fmt: skip
            write_job(root / f"{run:02d}-{n}.json", job)
    (root / "spec.json").write_text(json.dumps(found, indent=1), "utf-8")
    return lab_id


def jobs(settings: Settings, lab_id: str) -> list[Path]:
    """In the order they are played."""
    return sorted(folder(settings, lab_id).glob("[0-9][0-9]-[0-9].json"))


def read_job(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text("utf-8"))


def write_job(path: Path, job: dict[str, Any]) -> None:
    """Whole or not at all: the other process may be reading it."""
    part = path.with_suffix(".part")
    part.write_text(json.dumps(job), "utf-8")
    for _try in range(20):
        try:
            part.replace(path)
            return
        except PermissionError:  # Windows, while the other side has it open
            time.sleep(0.05)
    part.replace(path)


def delete(settings: Settings, lab_id: str) -> None:
    shutil.rmtree(folder(settings, lab_id), ignore_errors=True)
