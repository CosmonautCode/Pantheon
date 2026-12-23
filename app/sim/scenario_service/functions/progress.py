"""A scenario in play. Its whole state is in ``world_state["scenario"]``, so it is saved, branched
and restored with the world. A scenario is a start to watch: it has no goal, nobody wins or loses,
and the world goes on after its last day with every power given back."""

from __future__ import annotations

import json
from typing import Any

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, world_state
from app.foundation.events_service import get_event_hub
from app.sim.narrator_service import get_narrator_manager
from app.sim.scenario_service.models import ScenarioData

__all__ = ["allowed", "begin", "check", "view"]

_KEY = "scenario"


def _record() -> dict[str, Any] | None:
    return json.loads(world_state.get(_KEY) or "null")


def _save(record: dict[str, Any]) -> None:
    world_state.set_value(_KEY, json.dumps(record))


def begin(data: ScenarioData, round_no: int) -> None:
    """Book the scenario's steps."""
    for step in data.steps:
        get_narrator_manager().create_script(
            round_no, title=step.title, at_round=village_time.round_at(step.day, step.hour),
            action=step.action, params=step.params, repeat_hours=step.repeat_hours,
        )  # fmt: skip
    _save({"data": data.model_dump(mode="json"), "status": "playing"})


def check(round_no: int) -> None:
    """Between two hours: is its last day over? Then every power is the Overseer's again."""
    record = _record()
    if not record or record["status"] != "playing":
        return
    data = ScenarioData.model_validate(record["data"])
    if round_no < village_time.round_at(data.days, data.end_hour):
        return
    record["status"] = "told"
    _save(record)
    events.append(round_no, "scenario_over", actor="overseer",
                  text=f"The story of {data.label} is told. The island goes on.")  # fmt: skip
    get_event_hub().publish("scenario.over")


def allowed(power: str) -> bool:
    """Whether the Overseer may use ``power`` now: some scenarios hold most of them back."""
    record = _record()
    if not record or record["status"] != "playing":
        return True
    powers = record["data"].get("powers")
    return powers is None or power in powers


def view(round_no: int) -> dict[str, Any] | None:
    """For the story card over the map."""
    record = _record()
    if not record:
        return None
    data = ScenarioData.model_validate(record["data"])
    left = max(0, village_time.round_at(data.days, data.end_hour) - round_no)
    return {"key": data.key, "label": data.label, "tagline": data.tagline, "story": data.story,
            "status": record["status"], "hours_left": left, "days": data.days,
            "powers": data.powers}  # fmt: skip
