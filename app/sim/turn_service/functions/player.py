"""The user's own villager takes turns (plan 27).

When the round reaches the user, the world waits. The user acts through the same tools and the
same budget as a model turn. The turn ends when the user ends it, when the actions are spent,
or when the user does nothing for the turn's time limit. The pause stops that timer.

Module-level state: the timer settings and the one turn that is open now, if any.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any

from app.agent.tool_service import get_tool_manager
from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.repositories import bodies, observations, turns
from app.foundation.events_service import get_event_hub
from app.sim.turn_service.errors import NotYourTurn
from app.sim.turn_service.functions import budgets, gate, perceive, view
from app.sim.turn_service.models.turn import TurnOutcome

__all__ = ["act", "active", "configure", "end", "offered", "reset", "take"]

LONG_KINDS = frozenset({"regular", "boost", "event_leader"})
_TICK = 0.25
_turn_seconds = 120.0
_reply_seconds = 60.0


@dataclass
class _Turn:
    run: TurnRun
    seconds: float
    left: float
    trigger: list[str] = field(default_factory=list)
    done: asyncio.Event = field(default_factory=asyncio.Event)


_open: _Turn | None = None


def configure(*, turn_seconds: float, reply_seconds: float) -> None:
    global _turn_seconds, _reply_seconds
    _turn_seconds, _reply_seconds = max(5.0, turn_seconds), max(5.0, reply_seconds)


def reset() -> None:
    global _open, _turn_seconds, _reply_seconds
    _open, _turn_seconds, _reply_seconds = None, 120.0, 60.0


def active() -> dict[str, Any] | None:
    """The open turn for the You tab, or ``None``. The free end action is not counted."""
    if _open is None:
        return None
    run = _open.run
    return {
        "kind": run.kind, "round": run.round, "turn_id": run.turn_id,
        "actions_left": max(0, run.calls_left - 1), "minutes_left": run.minutes_left,
        "seconds_left": round(_open.left), "seconds": _open.seconds, "trigger": _open.trigger,
    }  # fmt: skip


def _spent(run: TurnRun) -> bool:
    return run.ended or run.calls_left <= 1


async def _wait(turn: _Turn) -> None:
    """Hold until the turn is over. Only unpaused time counts against the timer."""
    while not turn.done.is_set() and not _spent(turn.run) and turn.left > 0:
        try:
            await asyncio.wait_for(turn.done.wait(), timeout=_TICK)
        except TimeoutError:
            if not gate.holding():
                turn.left -= _TICK


def _finish(run: TurnRun, timed_out: bool) -> None:
    intention = run.intention or "carry on"
    bodies.update(run.slug, mood_word=run.mood, intention=intention)
    unseen = observations.unseen(limit=200)
    if unseen:
        observations.mark_seen(unseen[-1]["id"])
    note = "the time ran out" if timed_out else "played by the user"
    turns.finish(run.turn_id, status="done", mood=run.mood, intention=intention,
                 output_text=f"({note})")  # fmt: skip


async def take(slug: str, kind: str, round_no: int, trigger: list[dict] | None = None):
    """The user's turn. Returns when it is over, like ``pipeline.run_turn``."""
    global _open
    hub = get_event_hub()
    with agents.use(slug):
        body = bodies.get(slug)
        if body is None or body.status not in ("awake", "detained"):
            return TurnOutcome(slug, kind, None, "skipped")
        calls, minutes = budgets.for_kind(kind)
        run = TurnRun(slug=slug, round=round_no, turn_id=turns.start(round_no, kind), kind=kind,
                      calls_left=calls, minutes_left=minutes, place=body.place)  # fmt: skip
        seconds = _turn_seconds if kind in LONG_KINDS else _reply_seconds
        texts = [str(e["text"]) for e in (trigger or []) if e.get("text")]
        turn = _open = _Turn(run, seconds, seconds, texts)
        hub.publish("turn.started", agent=slug, kind=kind, turn_id=run.turn_id, round=round_no,
                    place=run.place)  # fmt: skip
        hub.publish("player.turn", state="started", **(active() or {}))
        try:
            await _wait(turn)
        finally:
            _open = None
        _finish(run, timed_out=turn.left <= 0 and not _spent(run))
    perceive.deliver_new()
    hub.publish("player.turn", state="ended", kind=kind, turn_id=run.turn_id)
    hub.publish("turn.ended", agent=slug, kind=kind, turn_id=run.turn_id, status="done",
                mood=run.mood, intention=run.intention)  # fmt: skip
    return TurnOutcome(slug, kind, run.turn_id, "done", tuple(run.events))


def _turn() -> _Turn:
    if _open is None:
        raise NotYourTurn("it is not your turn")
    return _open


def offered() -> list[dict[str, Any]]:
    """The tools open to the user now, with their forms. Empty outside the user's turn."""
    if _open is None:
        return []
    tools = get_tool_manager()
    with agents.use(_open.run.slug):
        defs = tools.defs_for(view.gates(_open.run))
    return [tools.describe(d) for d in defs if d.name != "end_turn"]


async def act(name: str, args: dict[str, Any]) -> str:
    """One action in the open turn. Raises ``ValueError`` for a tool that is not open here."""
    turn = _turn()
    tools = get_tool_manager()
    with agents.use(turn.run.slug):
        found = {d.name: d for d in tools.defs_for(view.gates(turn.run))}.get(name)
        if found is None or name == "end_turn":
            raise ValueError(f"{name} is not open to you here and now")
        kwargs = tools.check_args(found, args)
        result = await tools.invoke(found, SimpleNamespace(deps=turn.run), kwargs)
    turn.left = turn.seconds  # the timer counts idle time: each action starts it again
    if _spent(turn.run):
        turn.done.set()
    get_event_hub().publish("player.turn", state="acted", **(active() or {}))
    return result


def end(mood: str | None = None, intention: str | None = None) -> None:
    """End the open turn. The end costs no action, as for the model."""
    turn = _turn()
    if mood:
        turn.run.mood = " ".join(mood.split())[:40]
    if intention:
        turn.run.intention = " ".join(intention.split())[:120]
    turn.run.ended = True
    turn.done.set()
