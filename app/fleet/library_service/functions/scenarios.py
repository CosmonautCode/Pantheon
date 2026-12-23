"""Your own scenarios in the library (plan 39): one JSON file each, beside the maps and agents."""

from __future__ import annotations

from pathlib import Path

from app.fleet.library_service.functions import files
from app.sim.scenario_service import ScenarioData, ScenarioManager

__all__ = ["delete", "read_all", "write"]


def _folder(root: Path) -> Path:
    return root / "scenarios"


def read_all(root: Path, scenarios: ScenarioManager) -> list[ScenarioData]:
    return scenarios.read(files.read_all(_folder(root)))


def write(root: Path, data: ScenarioData, taken: set[str]) -> ScenarioData:
    """Saved under a free key made from its name."""
    key = files.unique(files.slug(data.label), taken)
    data = data.model_copy(update={"key": key if len(key) > 1 else f"{key}-own", "builtin": False})
    files.write(_folder(root), data.key, data.model_dump(mode="json"))
    return data


def delete(root: Path, key: str) -> bool:
    return files.remove(_folder(root), key)
