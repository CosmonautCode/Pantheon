"""Rounds (doc 03): who acts in what order, reactions after each turn, night jobs.

The turns of a round play through the job runner (``lanes``, plan 31): one at a time in turn
mode, at different places at the same time in dynamic mode.

Module-level state: hooks other domains register to run at the start of each round (the
Clerk counting votes, the Warden ruling) and at night (diaries, reviews).
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, observations
from app.foundation.events_service import get_event_hub
from app.sim.a2a_service import get_a2a_manager
from app.sim.turn_service.functions import gate, lanes, perceive, pipeline, player, reactions
from app.sim.turn_service.models.turn import TurnOutcome
from app.world.disaster_service import get_disaster_manager
from app.world.gathering_service import get_gathering_manager
from app.world.needs_service import get_needs_manager
from app.world.village_service import get_village_manager
from app.world.work_service import get_work_manager

__all__ = ["add_after_hook", "add_round_hook", "order", "play_alerts", "reset_hooks", "run_round",
           "take_turn"]  # fmt: skip

logger = logging.getLogger(__name__)
RoundHook = Callable[[int], Awaitable[None]]
MAX_CONVERSATION_TURNS = 16
_hooks: list[RoundHook] = []
_after: list[RoundHook] = []


def add_round_hook(hook: RoundHook) -> None:
    _hooks.append(hook)


def add_after_hook(hook: RoundHook) -> None:
    """``hook`` runs between two hours, with the number of the hour to come (plan 39)."""
    _after.append(hook)


def reset_hooks() -> None:
    _hooks.clear()
    _after.clear()


async def take_turn(
    slug: str, kind: str, round_no: int, trigger: list[dict] | None = None
) -> TurnOutcome:
    """One turn: the user's own villager plays it by hand (plan 27), the others by model."""
    if agents.is_player(slug):
        return await player.take(slug, kind, round_no, trigger)
    return await pipeline.run_turn(slug, kind, round_no, trigger)


def _waiting(slug: str) -> bool:
    with agents.use(slug):
        return any(o["kind"] == perceive.TO_ME for o in observations.unseen(limit=20))


def order(round_no: int, living: list[Body]) -> list[str]:
    """Emergencies first, then agents with something waiting, then the rest rotating."""
    needs = get_needs_manager()
    held = get_village_manager().paused_agents() | get_work_manager().working(round_no)
    awake = [b for b in living if b.status == "awake" and b.slug not in held]
    if not awake:
        return []
    shift = round_no % len(awake)
    rotated = awake[shift:] + awake[:shift]
    urgent = [b.slug for b in rotated if needs.urgent(b)]
    waiting = [b.slug for b in rotated if b.slug not in urgent and _waiting(b.slug)]
    rest = [b.slug for b in rotated if b.slug not in urgent and b.slug not in waiting]
    return urgent + waiting + rest


async def _play_conversations(round_no: int, place: str | None = None) -> list[TurnOutcome]:
    """Play every active conversation to its end: one line per turn, speakers alternating.
    ``place``: only the conversations there (dynamic mode); None: all of them."""
    a2a = get_a2a_manager()
    done: list[TurnOutcome] = []
    for _ in range(MAX_CONVERSATION_TURNS):
        waiting = [w for w in a2a.conversations_to_play() if place is None or _at(w[1], place)]
        if not waiting:
            break
        for conversation_id, speaker, frame in waiting:
            await gate.wait_if_paused()
            done.append(await take_turn(speaker, "conversation", round_no, [{"text": frame}]))
            a2a.advance_conversation(conversation_id)
    return done


def _at(slug: str, place: str) -> bool:
    body = bodies.get(slug)
    return body is not None and body.place == place


async def _hold_events(round_no: int) -> list[TurnOutcome]:
    """Scenes due now: the leader gets a 6-action turn, each other speaker a 2-action turn."""
    gathering = get_gathering_manager()
    busy = get_village_manager().paused_agents() | get_work_manager().working(round_no)
    done: list[TurnOutcome] = []
    for event in gathering.starting(round_no, busy):
        perceive.deliver_new()
        for step in event["steps"]:
            await gate.wait_if_paused()
            done.append(await take_turn(step["slug"], step["kind"], round_no, [step["trigger"]]))
        await gathering.hold(event, round_no)
        perceive.deliver_new()
    return done


async def _play(job: lanes.Job, round_no: int) -> tuple[list[TurnOutcome], list[lanes.Job]]:
    """One job of the round. A turn's follow-ups: its reactions, then the conversations (all
    of them in turn mode, the ones at the villager's place in dynamic mode)."""
    if job.kind == "talk":
        place = None if job.place == lanes.VILLAGE else job.place
        return await _play_conversations(round_no, place), []
    slug = job.slug or ""
    if job.kind == "regular":
        body = bodies.get(slug)
        if body is None or body.status != "awake":
            return [], []
    await gate.wait_if_paused()
    outcome = await take_turn(slug, job.kind, round_no, job.trigger)
    follow: list[lanes.Job] = []
    if job.kind == "regular":
        follow = [lanes.Job(target, "reaction", trigger) for target, trigger
                  in reactions.queue(list(outcome.events), from_reaction=False)]  # fmt: skip
    if not lanes.dynamic():
        if job.kind == "regular":
            follow.append(lanes.Job(None, "talk", place=lanes.VILLAGE))
    else:
        body = bodies.get(slug)
        if body is not None and body.place:
            follow.append(lanes.Job(None, "talk", place=body.place))
    return [outcome], follow


async def _panic(round_no: int) -> list[TurnOutcome]:
    """Doc 35: a zombie is at a place. Everyone there gets a reaction turn at once, before any
    other turn (to run, shout, shoot or fight); then it attacks someone who is still there."""
    disasters = get_disaster_manager()
    done: list[TurnOutcome] = []
    seen = disasters.alarm(round_no)
    perceive.deliver_new()
    for slug, text in seen.items():
        if disasters.danger(slug) is None:  # gone, or the zombie is down
            continue
        await gate.wait_if_paused()
        done.append(await take_turn(slug, "reaction", round_no, [{"text": text}]))
    disasters.zombies_attack(round_no)
    perceive.deliver_new()
    return done


async def _turn_with_reactions(slug: str, round_no: int) -> list[TurnOutcome]:
    """One villager's turn with its reactions and conversations, through the runner."""
    return await lanes.run([slug], lambda job: _play(job, round_no))


async def play_alerts() -> list[TurnOutcome]:
    """The turns of those just alerted (``alerts.py``), when no hour is being played."""
    round_no = get_village_manager().current_round()
    return await lanes.run([], lambda job: _play(job, round_no))


async def _run_hooks(hooks: list[RoundHook], round_no: int) -> None:
    for hook in list(hooks):
        try:
            await hook(round_no)
        except Exception:  # noqa: BLE001 - one broken system job must not stop the village
            logger.exception("Round hook %s failed", getattr(hook, "__name__", hook))


async def run_round() -> list[TurnOutcome]:
    """Play one village hour, then move the clock on."""
    village = get_village_manager()
    round_no = village.current_round()
    hub = get_event_hub()
    hub.publish("round.started", round=round_no, time=village_time.label(round_no))
    reactions.new_round()
    hub.publish("system.status", state="hour_start",
                text="Start of the hour: needs change, then the Clerk, the Warden, the boat, "
                "the Printer and the night work run before the first turn.")  # fmt: skip
    get_needs_manager().tick_all(round_no)
    perceive.deliver_new()
    await _run_hooks(_hooks, round_no)
    perceive.deliver_new()
    outcomes: list[TurnOutcome] = await _panic(round_no)
    scenes = await _hold_events(round_no)
    outcomes += scenes
    # Plan 39: a scene turn takes the place of the normal one (the user's villager keeps both).
    spoke = {o.slug for o in scenes if o.status == "done" and not agents.is_player(o.slug)}
    slugs = [s for s in order(round_no, bodies.all_bodies()) if s not in spoke]
    outcomes += await lanes.run(slugs, lambda job: _play(job, round_no))
    hub.publish("round.ended", round=round_no, turns=len(outcomes))
    village.advance()
    await _run_hooks(_after, round_no + 1)
    return outcomes
