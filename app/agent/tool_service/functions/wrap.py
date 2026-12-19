"""Turn a ``ToolDef`` into a pydantic-ai ``Tool`` that keeps the turn's budget and records.

Each call takes one action from the budget and the tool's village minutes. A place tool is
shown to the model only while the villager is at its place and the place is open, so a walk
during the turn changes the tools offered; a call that comes anyway is refused. After a call too
many (the turn is over, or has no actions left), only ``end_turn`` is shown. A ``Refused`` call
gives the minutes back, and the action too (up to ``FREE_REFUSALS`` a turn). Every call is
stored in the agent's ``tool_calls`` and streamed to the Viewer. A bug inside a tool is logged
and reported to the model as a failure, never raised.
"""

from __future__ import annotations

import functools
import inspect
import json
import logging
import typing
from typing import Any

from pydantic_ai import RunContext, Tool
from pydantic_ai.tools import ToolDefinition

from app.agent.tool_service.functions import gating, registry
from app.foundation.common_service.models.tools import (
    REGULAR_ONLY,
    Refused,
    ToolDef,
    TurnOver,
    TurnRun,
)
from app.foundation.database_service.repositories import bodies, events, turns
from app.foundation.events_service import get_event_hub

__all__ = ["build", "invoke"]

logger = logging.getLogger(__name__)


def _record(run: TurnRun, name: str, kwargs: dict[str, Any], result: str, refused: bool) -> None:
    args = json.dumps(kwargs, ensure_ascii=False, default=str)
    turns.record_call(
        run.turn_id, name, args, result, refused=refused, round_no=run.round, place=run.place
    )
    get_event_hub().publish(
        "turn.tool", agent=run.slug, turn_id=run.turn_id, tool=name, args=kwargs,
        result=result[:400], refused=refused,
    )  # fmt: skip


def _publish_new_events(run: TurnRun) -> None:
    """Send the world events this call made to the Viewer now, not when the turn ends."""
    hub = get_event_hub()
    for event_id in run.events[run.published :]:
        found = events.get(event_id)
        if found is not None:
            hub.publish("world.event", event=found)
    run.published = len(run.events)


async def invoke(defn: ToolDef, ctx: Any, kwargs: dict[str, Any]) -> str:
    """Run one tool call for ``ctx.deps``: take the action and the minutes, record, publish.

    The model's tool wrapper and the user's own villager (plan 27) both act through here, so
    budgets, refusals and records are the same for both.
    """
    run = ctx.deps
    refused = True
    try:
        me = bodies.get(run.slug)
        if me is not None and me.is_dead:  # struck down during their own turn
            raise TurnOver("You have died. Your turn is over.")
        if not gating.at_place(defn, run.place):  # the turn's tools were picked elsewhere
            raise Refused(f"You cannot {defn.name.replace('_', ' ')} here: you have left the "
                          "place where it works. Go back there first.")  # fmt: skip
        if defn.places and not run.place_open:
            raise Refused("This place is closed now.")
        run.take_call(free=defn.free)
        try:
            func, minutes = defn.func, defn.minutes
            if defn.later and minutes > run.minutes_left and run.kind in REGULAR_ONLY:
                func, minutes = defn.later, 0  # too long for this hour: book it for the next
            run.spend(minutes)
            try:
                before = run.place
                result = await func(ctx, **kwargs) + _arrived(run, before)
                refused = False
            except Refused:
                run.minutes_left += minutes
                raise
        except Refused:
            run.give_back()  # the world said no: the action is not used up
            raise
    except (Refused, TurnOver) as err:
        run.over = run.over or isinstance(err, TurnOver)
        result = str(err)
    except Exception as err:  # noqa: BLE001 - a tool bug must not end the village
        logger.exception("Tool %s failed", defn.name)
        result = f"That did not work ({type(err).__name__})."
    if run.walked:
        result, run.walked = f"{run.walked} {result}", ""
    _record(run, defn.name, kwargs, result, refused)
    _publish_new_events(run)
    return result


def _arrived(run: TurnRun, before: str) -> str:
    """After a move: the place actions the villager has now, so the model knows the new list."""
    if run.place == before or not run.offered:
        return ""
    if not run.place_open:
        return " It is closed now: its own actions come back when it opens."
    here = sorted(d.name for d in registry.all_defs()
                  if d.places and d.name in run.offered and gating.usable(d, run))  # fmt: skip
    return f" Here you can now also: {', '.join(here)}." if here else ""


def build(defn: ToolDef) -> Tool:
    func = defn.func

    async def offer(ctx: RunContext[TurnRun], tool_def: ToolDefinition) -> ToolDefinition | None:
        run = ctx.deps
        if run.over and not defn.free:  # not sooner: a new tool list costs a local model its cache
            return None
        return tool_def if gating.usable(defn, run) else None

    @functools.wraps(func)
    async def call(ctx: RunContext[TurnRun], **kwargs: Any) -> str:
        result = await invoke(defn, ctx, kwargs)
        return result if ctx.deps.ended else f"{result} {ctx.deps.left()}"

    call.__signature__ = inspect.signature(func, eval_str=True)  # type: ignore[attr-defined]
    call.__annotations__ = typing.get_type_hints(func)
    return Tool(call, takes_ctx=True, name=defn.name, prepare=offer)
