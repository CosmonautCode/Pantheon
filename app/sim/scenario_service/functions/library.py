"""The scenario files: the built-in ones beside this service, and the player's own in the library.
A scenario from someone else is data only: it is checked here and can hold no code."""

from __future__ import annotations

import json
import logging
from functools import cache
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from app import defaults
from app.foundation.sim_settings_service import get_sim_settings_manager
from app.sim.narrator_service import get_narrator_manager
from app.sim.scenario_service.functions import metrics
from app.sim.scenario_service.models import ScenarioData
from app.world.governance_service import get_governance_manager

__all__ = ["built_in", "problems", "read", "settings_of"]

logger = logging.getLogger(__name__)
_DATA = Path(__file__).resolve().parent.parent / "data"
_ORDER = ("last-light", "the-usurper", "two-houses", "plague-ship", "the-long-winter")


@cache
def built_in() -> tuple[ScenarioData, ...]:
    found = [ScenarioData.model_validate({**json.loads(p.read_text("utf-8")), "builtin": True})
             for p in sorted(_DATA.glob("*.json"))]  # fmt: skip
    return tuple(sorted(found, key=lambda s: _ORDER.index(s.key)))


def read(raw: list[dict[str, Any]]) -> list[ScenarioData]:
    """The player's own files; one that is broken is skipped."""
    found = []
    for data in raw:
        try:
            found.append(ScenarioData.model_validate({**data, "builtin": False}))
        except ValidationError as err:
            logger.warning("skipping scenario %s: %s", data.get("key"), err)
    return found


def settings_of(data: ScenarioData) -> dict[str, Any]:
    """The world's settings: the government preset, then the scenario's own over it."""
    if not data.government:
        return dict(data.values)
    preset = get_governance_manager().presets()["presets"][data.government]["values"]
    return {**preset, **data.values}


def problems(data: ScenarioData) -> list[str]:
    """Why it cannot be played (empty: it can)."""
    found = []
    actions = get_narrator_manager().script_actions()
    for step in data.steps:
        if step.action not in actions:
            found.append(f"{step.title}: there is no action called {step.action}")
    marks = [data.medals] if data.medals else []
    for condition in [*data.win, *data.lose, *marks]:
        if condition.metric not in metrics.LABELS:
            found.append(f"nothing measures {condition.metric}")
    if data.government and data.government not in get_governance_manager().presets()["presets"]:
        found.append(f"there is no government preset called {data.government}")
    unknown = set(data.values) - set(defaults.FACTORY)
    if unknown:
        found.append(f"unknown settings: {', '.join(sorted(unknown))}")
    if not found:
        try:
            get_sim_settings_manager().validate(settings_of(data))
        except ValueError as err:
            found.append(str(err))
    return found
