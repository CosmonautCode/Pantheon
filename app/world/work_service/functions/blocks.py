"""Work blocks (doc 34, O11): ``start_shift(hours)`` works 1 to 4 hours in a row. Each hour of
the block the round plays one shift for the villager (the same pay and goods as ``work``) and
gives it no model turn. The block ends early, and the villager gets its turn back, when:
someone speaks to it directly or makes it an offer or a request, fullness falls under 20,
health under 40 or energy under the tired level, the lunch break or the end of the work day
comes, or an emergency happens where it works.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, world_state
from app.world.work_service.functions import shift

__all__ = [
    "MAX_HOURS", "TOOLS", "active", "book_shift", "book_work", "end", "on_round", "start_shift",
    "working",
]  # fmt: skip

MAX_HOURS = 4
_DIRECT = {"said", "asked", "whispered", "conversation_asked", "offered", "requested",
           "insulted", "shoved", "punched", "gave", "letter_sent"}  # fmt: skip
_EMERGENCY = {"fire", "died", "collapsed", "fainted", "detained", "arrested", "broke_in",
              "attacked", "killed", "fire_started", "zombie_here", "turned"}  # fmt: skip


def _load() -> dict[str, dict]:
    return json.loads(world_state.get("work_blocks") or "{}")


def _save(found: dict[str, dict]) -> None:
    world_state.set_value("work_blocks", json.dumps(found))


def active(slug: str) -> dict | None:
    return _load().get(slug)


def working(round_no: int) -> set[str]:
    """Who worked a block shift this round (they take no turn)."""
    found = json.loads(world_state.get("block_round") or "{}")
    return set(found.get("slugs", [])) if found.get("round") == round_no else set()


async def start_shift(ctx: RunContext[TurnRun], hours: int) -> str:
    """Work several hours in a row here (1 to 4), as with work, without stopping each hour.
    Being spoken to, hunger, lunch or the end of the day ends the block early.

    Args:
        hours: How many hours to work (1 to 4).
    """
    run = ctx.deps
    if not 1 <= hours <= MAX_HOURS:
        raise Refused(f"Work 1 to {MAX_HOURS} hours in a row.")
    event_id, found = shift.play(run.slug, run.place, run.round)
    run.events.append(event_id)
    blocks = _load()
    if hours > 1:
        blocks[run.slug] = {"place": run.place, "left": hours - 1, "seen": event_id}
    else:
        blocks.pop(run.slug, None)
    _save(blocks)
    until = village_time.hour_of(run.round) + hours
    pay = "The Treasury pays your salary" if found["public"] else "You are paid"
    place = run.place.replace("_", " ")
    return (f"You start work at the {place} until about {until:02d}:00.{found['note']} "
            f"{pay} at 18:00. You will not act again until the block ends; anyone speaking to "
            "you ends it.")  # fmt: skip


def _book(run: TurnRun, hours: int) -> str:
    """A block that starts next hour: this hour is too far gone for a shift (plan 39)."""
    if not 1 <= hours <= MAX_HOURS:
        raise Refused(f"Work 1 to {MAX_HOURS} hours in a row.")
    shift.check(run.slug, run.place, run.round)
    hour = village_time.hour_of(run.round + 1)
    if hour == defaults.LUNCH_HOUR or not defaults.WORK_FROM <= hour < defaults.WORK_TO:
        raise Refused("Too little of this hour is left for a shift, and next hour is not a "
                      "working hour.")  # fmt: skip
    _save(_load() | {run.slug: {"place": run.place, "left": hours, "seen": 0, "booked": True}})
    return (f"Too little of this hour is left, so you start work here at {hour:02d}:00. Stay here "
            "until then.")  # fmt: skip


async def book_shift(ctx: RunContext[TurnRun], hours: int) -> str:
    return _book(ctx.deps, hours)


async def book_work(ctx: RunContext[TurnRun]) -> str:
    return _book(ctx.deps, 1)


def _stop_reason(slug: str, block: dict, round_no: int) -> str | None:
    body = bodies.get(slug)
    hour = village_time.hour_of(round_no)
    if body is None or body.is_dead or body.status != "awake" or body.place != block["place"]:
        return "you are no longer at work"
    if body.fullness < 20 or body.health < 40:
        return "you are too hungry or unwell to go on"
    if body.energy < defaults.TIRED_ENERGY:
        return "you are too tired to go on"
    if hour == defaults.LUNCH_HOUR or hour >= defaults.WORK_TO or hour < defaults.WORK_FROM:
        return "the work hours are over" if hour != defaults.LUNCH_HOUR else "it is lunch"
    for event in events.after(block["seen"], 300):
        if event["target"] == slug and event["kind"] in _DIRECT and event["actor"] != slug:
            return "someone wants you"
        if event["place"] == block["place"] and event["kind"] in _EMERGENCY:
            return "something has happened here"
    return None


def end(slug: str, round_no: int, reason: str) -> None:
    blocks = _load()
    if blocks.pop(slug, None) is None:
        return
    _save(blocks)
    events.append(round_no, "shift_ended", actor=slug, target=slug, place=None, public=False,
                  text=f"You stop working: {reason}.")  # fmt: skip


def on_round(round_no: int) -> list[str]:
    """Play one shift for each villager in a block; end the blocks that must end."""
    played = []
    for slug, block in list(_load().items()):
        if block.pop("booked", False):  # it starts now: what was said before does not end it
            block["seen"] = max((e["id"] for e in events.latest(1)), default=0)
        reason = _stop_reason(slug, block, round_no)
        if reason is None:
            try:
                event_id, _ = shift.play(slug, block["place"], round_no)
            except Refused as err:
                reason = str(err).rstrip(".").lower()
        if reason is not None:
            end(slug, round_no, reason)
            continue
        played.append(slug)
        blocks = _load()
        block.update(left=block["left"] - 1, seen=event_id)
        if block["left"] <= 0:
            blocks.pop(slug, None)
        else:
            blocks[slug] = block
        _save(blocks)
    world_state.set_value("block_round", json.dumps({"round": round_no, "slugs": played}))
    return played


_WORKPLACES = frozenset(shift.JOBS)
TOOLS = (ToolDef(start_shift, tier="place", places=_WORKPLACES, minutes=45, kinds=REGULAR_ONLY,
                 later=book_shift),)  # fmt: skip
