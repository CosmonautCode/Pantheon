"""A scenario in play. Its whole state is in ``world_state["scenario"]``, so it is saved, branched
and restored with the world: a branch from a kept night is a second try from that night."""

from __future__ import annotations

import json
from typing import Any

from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events, world_state
from app.foundation.events_service import get_event_hub
from app.sim.narrator_service import get_narrator_manager
from app.sim.scenario_service.functions import metrics
from app.sim.scenario_service.models import ScenarioData
from app.world.village_service import get_village_manager

__all__ = ["allowed", "begin", "check", "view"]

_KEY = "scenario"
_MEDAL_POINTS = {"gold": 20, "silver": 10, "bronze": 0}


def _record() -> dict[str, Any] | None:
    return json.loads(world_state.get(_KEY) or "null")


def _save(record: dict[str, Any]) -> None:
    world_state.set_value(_KEY, json.dumps(record))


def begin(data: ScenarioData, round_no: int) -> None:
    """Book the scenario's steps and start to watch its goals."""
    for step in data.steps:
        get_narrator_manager().create_script(
            round_no, title=step.title, at_round=village_time.round_at(step.day, step.hour),
            action=step.action, params=step.params, repeat_hours=step.repeat_hours,
        )  # fmt: skip
    _save({"data": data.model_dump(mode="json"), "status": "playing", "result": None,
           "started_with": metrics.value("living")})  # fmt: skip


def _medal(data: ScenarioData) -> str:
    marks = data.medals
    if marks is None:
        return "gold"
    reached = metrics.value(marks.metric, marks.groups)
    if metrics.OPS[marks.op](reached, marks.gold):
        return "gold"
    return "silver" if metrics.OPS[marks.op](reached, marks.silver) else "bronze"


def _finish(record: dict[str, Any], data: ScenarioData, round_no: int, won: bool,
            why: str) -> None:  # fmt: skip
    share = len([c for c in data.win if metrics.met(c)]) / len(data.win)
    alive, at_first = metrics.value("living"), max(1, record["started_with"])
    medal = _medal(data) if won else None
    score = round(50 * (1 if won else share * 0.6) + 30 * min(1, alive / at_first)
                  + (_MEDAL_POINTS[medal] if medal else 0))  # fmt: skip
    record.update(status="won" if won else "lost", result={
        "won": won, "why": why, "medal": medal, "score": score, "round": round_no,
        "time": village_time.label(round_no), "alive": alive, "at_first": at_first})  # fmt: skip
    _save(record)
    get_app_settings_manager().record_score(data.key, score, medal)
    get_village_manager().set_paused(True)
    events.append(round_no, "scenario_over", actor="overseer",
                  text=f"{data.label} is {record['status']}. {why}",
                  data={"won": won, "medal": medal, "score": score})  # fmt: skip
    get_event_hub().publish("scenario.over", won=won)


def check(round_no: int) -> None:
    """Between two hours: has it been won or lost?"""
    record = _record()
    if not record or record["status"] != "playing":
        return
    data = ScenarioData.model_validate(record["data"])
    if metrics.value("living") == 0:
        return _finish(record, data, round_no, False, "Nobody is left on the island.")
    for condition in data.lose:
        if metrics.met(condition):
            reached = metrics.value(condition.metric, condition.groups)
            return _finish(record, data, round_no, False,
                           f"{metrics.LABELS[condition.metric]}: {reached}.")  # fmt: skip
    over = round_no >= village_time.round_at(data.days, data.end_hour)
    early = data.early is not None and village_time.day_of(round_no) >= data.early
    if (over or early) and all(metrics.met(c) for c in data.win):
        return _finish(record, data, round_no, True, "Every goal is met.")
    if over:
        missed = next(c for c in data.win if not metrics.met(c))
        _finish(record, data, round_no, False, f"Time is up. Not met: {metrics.words(missed)}.")
    return None


def allowed(power: str) -> bool:
    """Whether the Overseer may use ``power`` now: some scenarios hold most of them back."""
    record = _record()
    if not record or record["status"] != "playing":
        return True
    powers = record["data"].get("powers")
    return powers is None or power in powers


def view(round_no: int) -> dict[str, Any] | None:
    """For the goal card: the goals with their figures now, the time left and the result."""
    record = _record()
    if not record:
        return None
    data = ScenarioData.model_validate(record["data"])
    left = max(0, village_time.round_at(data.days, data.end_hour) - round_no)

    def rows(conditions: list) -> list[dict[str, Any]]:
        return [{"text": metrics.words(c), "now": metrics.value(c.metric, c.groups),
                 "met": metrics.met(c)} for c in conditions]  # fmt: skip

    return {"key": data.key, "label": data.label, "tagline": data.tagline, "story": data.story,
            "status": record["status"], "result": record["result"], "hours_left": left,
            "days": data.days, "win": rows(data.win), "lose": rows(data.lose),
            "powers": data.powers}  # fmt: skip
