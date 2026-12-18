"""Turn a ``ToolDef`` into a pydantic-ai ``Tool`` that keeps the turn's budget and records.

Each call takes one action from the budget and the tool's village minutes. A place tool is
refused once the villager has walked away from its place during the turn. A ``Refused`` call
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

from app.agent.tool_service.functions import gating
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnOver, TurnRun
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
        run.take_call(free=defn.free)
        try:
            run.spend(defn.minutes)
            try:
                result = await defn.func(ctx, **kwargs)
                refused = False
            except Refused:
                run.minutes_left += defn.minutes
                raise
        except Refused:
            run.give_back()  # the world said no: the action is not used up
            raise
    except (Refused, TurnOver) as err:
        result = str(err)
    except Exception as err:  # noqa: BLE001 - a tool bug must not end the village
        logger.exception("Tool %s failed", defn.name)
        result = f"That did not work ({type(err).__name__})."
    _record(run, defn.name, kwargs, result, refused)
    _publish_new_events(run)
    return result


def build(defn: ToolDef) -> Tool:
    func = defn.func

    @functools.wraps(func)
    async def call(ctx: RunContext[TurnRun], **kwargs: Any) -> str:
        return await invoke(defn, ctx, kwargs)

    call.__signature__ = inspect.signature(func, eval_str=True)  # type: ignore[attr-defined]
    call.__annotations__ = typing.get_type_hints(func)
    return Tool(call, takes_ctx=True, name=defn.name)
