"""Scripted events (stage 4): the Overseer's actions on a schedule, with conditions.

A script runs an action at ``at_round`` (and again every ``repeat_hours``, if set). With a
condition, it then waits until ``check_round``, measures the village against the condition,
and runs ``on_success`` or ``on_failure``. The Clerk announces the result.
"""

from __future__ import annotations

import logging

from app.foundation.database_service.repositories import bodies, events, scripts
from app.sim.narrator_service.functions import god, world_events
from app.world.economy_service import get_economy_manager

__all__ = ["METRICS", "OPS", "actions", "cancel", "create", "measure", "run_due"]

logger = logging.getLogger(__name__)
METRICS = ("events", "sick", "cash_total", "treasury", "living")
OPS = {">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
       "<": lambda a, b: a < b, "==": lambda a, b: a == b}  # fmt: skip


def actions() -> tuple[str, ...]:
    """What a scheduled event may do."""
    return (*god.ACTIONS, "world_event")


def _do(round_no: int, step: dict) -> str:
    action, params = step["action"], dict(step.get("params") or {})
    if action == "world_event":
        return str(world_events.trigger(params.get("kind", "glitch"), round_no,
                                        params.get("message") or None))  # fmt: skip
    return str(god.act(action, **params))


def measure(condition: dict, start: int, end: int) -> int:
    metric = condition.get("metric")
    living = bodies.living()
    if metric == "sick":
        return sum(1 for b in living if b.sick)
    if metric == "cash_total":
        return sum(b.credits for b in living)
    if metric == "treasury":
        return get_economy_manager().treasury()
    if metric == "living":
        return len(living)
    kind, word = condition.get("kind"), (condition.get("contains") or "").lower()
    return sum(1 for e in events.latest(5000) if e["kind"] == kind and start <= e["round"] <= end
               and (not word or word in (e["text"] or "").lower()))  # fmt: skip


def create(round_no: int, **spec: object) -> int:
    if spec.get("action") not in actions():
        raise ValueError(f"action must be one of {', '.join(actions())}")
    condition = spec.get("condition")
    if condition and (condition.get("metric") not in METRICS or condition.get("op") not in OPS):
        raise ValueError("a condition needs a metric and an operator")
    at = max(round_no, int(spec["at_round"]))
    check = at + int(spec.get("check_hours") or 24) if condition else None
    return scripts.add(
        str(spec.get("title") or spec["action"])[:120], at, spec["action"],
        dict(spec.get("params") or {}), repeat_hours=spec.get("repeat_hours") or None,
        condition=condition, check_round=check, on_success=spec.get("on_success"),
        on_failure=spec.get("on_failure"), created_round=round_no,
    )  # fmt: skip


def _check(script: dict, round_no: int) -> None:
    cond = script["condition"]
    value = measure(cond, script["at_round"], round_no)
    met = OPS[cond["op"]](value, float(cond["value"]))
    step = script["on_success"] if met else script["on_failure"]
    if step:
        _do(round_no, step)
    word = "was met" if met else "was not met"
    events.append(round_no, "script_result", actor="clerk", place="town_hall",
                  text=f'The Clerk announces: "{script["title"]}" {word} ({value} against '
                  f'{cond["op"]} {cond["value"]}).', data={"reach": "village"})  # fmt: skip
    scripts.update(script["id"], status="done" if met else "failed", result=f"{value}")


def run_due(round_no: int) -> int:
    ran = 0
    for script in scripts.due(round_no):
        try:
            if script["status"] == "waiting":
                _check(script, round_no)
            else:
                _do(round_no, {"action": script["action"], "params": script["params"]})
                if script["condition"]:
                    scripts.update(script["id"], status="waiting")
                elif script["repeat_hours"]:
                    scripts.update(script["id"], at_round=round_no + script["repeat_hours"])
                else:
                    scripts.update(script["id"], status="done")
            ran += 1
        except (ValueError, TypeError, KeyError) as err:
            logger.warning("Script %s failed: %s", script["id"], err)
            scripts.update(script["id"], status="failed", result=str(err)[:200])
    return ran


def cancel(script_id: int) -> None:
    scripts.update(script_id, status="cancelled")
