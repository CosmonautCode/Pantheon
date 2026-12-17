"""The job runner of a round (plan 31): turn mode or dynamic mode.

- Turn mode: one job at a time, in queue order.
- Dynamic mode: jobs at different places run at the same time, up to the lane cap (D7). At
  one place, the jobs run one at a time, in queue order (D3).

The runner reads the mode and the cap before each start, so a change applies at once (D2).
Running jobs always finish. A job's follow-ups (reactions, conversations) go to the front
of the queue, so turn mode keeps its order: turn, reactions, conversations, next turn (D9).

Module-level state: the places and agents in use, the walkers that wait for a place, the
hold for an engine restart, the cap source and a wake-up event.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

from app import defaults
from app.foundation.common_service import walks
from app.foundation.database_service.repositories import bodies
from app.foundation.events_service import get_event_hub
from app.sim.turn_service.functions import alerts
from app.sim.turn_service.models.turn import TurnOutcome

__all__ = ["DEFAULT_CAP", "VILLAGE", "Job", "Play", "dynamic", "hold", "idle", "release",
           "reset", "run", "running", "set_cap_source", "wake"]  # fmt: skip

VILLAGE = "*"  # a job that holds every place (turn mode's conversations)


@dataclass(eq=False)
class Job:
    slug: str | None  # None: a conversations job, which holds a place and no one agent
    kind: str  # regular, reaction, talk
    trigger: list[dict] | None = None
    place: str | None = None  # a talk job's place, or VILLAGE
    held: str | None = field(default=None, repr=False)  # the place lock this job holds


Play = Callable[[Job], Awaitable[tuple[list[TurnOutcome], list[Job]]]]

_places: dict[str, Job] = {}
_agents: dict[str, Job] = {}
_walkers: dict[str, int] = {}
_state = {"held": False, "running": 0, "waiting": 0}  # waiting: walkers outside a busy place
DEFAULT_CAP = 4  # until the runtime sets the cap source (the request concurrency)
_cap: list[Callable[[], int]] = [lambda: DEFAULT_CAP]
_wake: dict[int, asyncio.Event] = {}  # one per event loop (tests run many loops)


def _event() -> asyncio.Event:
    loop = id(asyncio.get_running_loop())
    if loop not in _wake:
        _wake.clear()
        _wake[loop] = asyncio.Event()
    return _wake[loop]


def wake() -> None:
    """Something changed (a job ended, the mode, the hold): look again."""
    try:
        _event().set()
    except RuntimeError:  # no running loop (a sync caller): no round is waiting
        pass


async def _changed() -> None:
    event = _event()
    event.clear()
    await event.wait()


def set_cap_source(source: Callable[[], int]) -> None:
    """How many turns may run at the same time in dynamic mode (read before each start)."""
    _cap[0] = source


def dynamic() -> bool:
    return defaults.TURN_MODE == "dynamic"


def running() -> int:
    return _state["running"]


def _thinking() -> int:
    """Turns that count against the cap: a walker waiting outside a busy place sends nothing
    to the model, so it gives its lane back while it waits."""
    return _state["running"] - _state["waiting"]


def _ready_walkers() -> int:
    """Walkers whose place is free: they come back before any new job starts."""
    return sum(n for place, n in _walkers.items() if place not in _places)


def hold() -> None:
    """Start no new job (an engine restart). Running jobs finish."""
    _state["held"] = True


def release() -> None:
    _state["held"] = False
    wake()


async def idle() -> None:
    """Wait until no job runs."""
    while _state["running"]:
        await _changed()


def reset() -> None:
    _places.clear()
    _agents.clear()
    _walkers.clear()
    _state.update(held=False, running=0, waiting=0)
    _wake.clear()
    _cap[0] = lambda: DEFAULT_CAP
    walks.set_hook(None)


def _place_of(job: Job) -> str:
    if job.place:
        return job.place
    body = bodies.get(job.slug) if job.slug else None
    return body.place if body and body.place else f"@{job.slug}"  # nowhere: its own lane


def _free(place: str, job: Job) -> bool:
    return place not in _places and place not in _walkers and (
        job.slug is None or job.slug not in _agents
    )  # fmt: skip


def _startable(queue: list[Job]) -> list[tuple[Job, str]]:
    if _state["held"] or VILLAGE in _places:
        return []
    if not dynamic():  # turn mode: the first job, when nothing runs
        return [(queue[0], _place_of(queue[0]))] if queue and not _state["running"] else []
    room = max(1, _cap[0]()) - _thinking() - _ready_walkers()
    picked: list[tuple[Job, str]] = []
    for job in queue:
        if len(picked) >= room:
            break
        if job.place == VILLAGE:  # a barrier: it waits for every running job
            if not _state["running"] and not picked:
                picked.append((job, VILLAGE))
            break
        place = _place_of(job)
        taken = any(p == place or (job.slug and j.slug == job.slug) for j, p in picked)
        if not taken and _free(place, job):
            picked.append((job, place))
    return picked


def _take(job: Job, place: str) -> None:
    job.held = place
    _places[place] = job
    if job.slug:
        _agents[job.slug] = job
    _state["running"] += 1


def _drop(job: Job) -> None:
    if job.held and _places.get(job.held) is job:
        del _places[job.held]
    if job.slug and _agents.get(job.slug) is job:
        del _agents[job.slug]
    job.held = None
    _state["running"] -= 1
    wake()


async def _cross(slug: str, origin: str, target: str) -> None:
    """D4: let go of the old place, then wait for the new one. A walker never holds two
    places, so two villagers who walk towards each other cannot deadlock. A walker waits
    before the jobs queued at the new place. While it waits it gives its lane back, and it
    takes one again before it goes on. The page hears when it starts and stops waiting
    (``walk.waiting``, ``walk.resumed``), so it does not count the walker as thinking."""
    job = _agents.get(slug)
    if job is None or job.held != origin or job.place:
        return  # not a turn that holds its place (a conversation line, an event turn)
    del _places[origin]
    job.held = None
    wake()
    _walkers[target] = _walkers.get(target, 0) + 1
    _state["waiting"] += 1
    wake()  # the lane this walker gave back may start another place's turn
    waited = False
    try:
        while target in _places or (dynamic() and _thinking() >= max(1, _cap[0]())):
            if not waited:
                waited = True
                get_event_hub().publish("walk.waiting", agent=slug, place=target)
            await _changed()
    finally:
        _state["waiting"] -= 1
        _walkers[target] -= 1
        if not _walkers[target]:
            del _walkers[target]
        if waited:
            get_event_hub().publish("walk.resumed", agent=slug, place=target)
    job.held = target
    _places[target] = job


def _add_follow_ups(queue: list[Job], follow: list[Job]) -> None:
    fresh = [j for j in follow if j.kind != "talk" or not any(
        q.kind == "talk" and q.place == j.place for q in queue
    )]  # fmt: skip
    queue[0:0] = fresh


async def run(slugs: list[str], play: Play) -> list[TurnOutcome]:
    """Play a ``regular`` job for each of ``slugs``, every follow-up, and alerts first."""
    queue = [Job(slug, "regular") for slug in slugs]
    tasks: dict[asyncio.Task, Job] = {}
    outcomes: list[TurnOutcome] = []
    walks.set_hook(_cross)
    try:
        while (queue := [Job(*a) for a in alerts.take()] + queue) or tasks:
            for job, place in _startable(queue):
                queue.remove(job)
                _take(job, place)
                task = asyncio.create_task(play(job), name=f"turn-{job.slug or place}")
                task.add_done_callback(lambda _t: wake())
                tasks[task] = job
            finished = [t for t in tasks if t.done()]
            if not finished:
                await _changed()
                continue
            for task in finished:
                job = tasks.pop(task)
                _drop(job)
                done, follow = task.result()  # a failed turn ends the round, as before
                outcomes += done
                _add_follow_ups(queue, follow)
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        for job in tasks.values():
            _drop(job)
        walks.set_hook(None)
    return outcomes
