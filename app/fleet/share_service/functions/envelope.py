"""A shared villager, map or scenario: one JSON file, ``{"pantheon": 1, "kind", "data"}``. What is
in it is checked against the game's own models, so it can carry only data: never code, and never a
key (a text that looks like one refuses the whole file)."""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import BaseModel, ValidationError

from app.fleet.library_service import AgentData, MapData
from app.fleet.share_service.errors import ShareError
from app.sim.scenario_service import ScenarioData

__all__ = ["FORMAT", "KINDS", "MAX_BYTES", "ShareError", "read", "write"]

FORMAT, MAX_BYTES = 1, 4_000_000
KINDS: dict[str, type[BaseModel]] = {"agent": AgentData, "map": MapData, "scenario": ScenarioData}
_SECRET = re.compile(r"nvapi-|sk-[A-Za-z0-9_-]{16}|-----BEGIN [A-Z ]*KEY|ghp_[A-Za-z0-9]{20}")


def _texts(value: Any) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [t for k, v in value.items() for t in (*_texts(k), *_texts(v))]
    if isinstance(value, list):
        return [t for v in value for t in _texts(v)]
    return []


def write(kind: str, data: BaseModel) -> str:
    found = data.model_dump(mode="json", exclude={"builtin", "based_on"})
    if kind == "map":  # a simulation's own copy of a map carries its id: not in a share
        found["key"] = found["key"].split("@")[0]
    return json.dumps({"pantheon": FORMAT, "kind": kind, "data": found}, indent=1)


def read(text: str) -> tuple[str, BaseModel]:
    """``(kind, its data)``. Raises ``ShareError``."""
    if len(text.encode("utf-8")) > MAX_BYTES:
        raise ShareError("That file is too big to be a Pantheon share.")
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as err:
        raise ShareError("That is not a Pantheon file.") from err
    if not isinstance(raw, dict) or raw.get("pantheon") != FORMAT or raw.get("kind") not in KINDS:
        raise ShareError("That is not a Pantheon file, or it is from a newer version.")
    if any(_SECRET.search(t) for t in _texts(raw)):
        raise ShareError("That file holds something like a key or a password, so it is refused.")
    try:
        data = KINDS[raw["kind"]].model_validate({**raw.get("data", {}), "builtin": False})
    except ValidationError as err:
        raise ShareError(f"That {raw['kind']} file is damaged: {err.errors()[0]['msg']}.") from err
    return raw["kind"], data
