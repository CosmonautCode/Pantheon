"""Play a world with nobody watching (plan 39, the Lab): make it or take it up again, and step it
hour by hour until its time is over, the world ends, or nobody wants it any more."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any

from app.agent.llm_service import get_llm_manager
from app.config import Settings
from app.fleet.runtime_service.functions import ai, rounds, simulations, world
from app.sim.turn_service import get_turn_manager
from app.world.village_service import get_village_manager

__all__ = ["play"]

TICK = 0.5
DEAD_HOURS, CALLS = 3, 5  # hours in which no call was answered (of at least so many): give up


def _open(settings: Settings, job: dict[str, Any]) -> str:
    sim_id, start = job["sim_id"], {}
    if sim_id:
        own = simulations.folder_settings(settings, sim_id)
        simulations.meta(settings, sim_id)
    else:
        sim_id, own, map_key = simulations.create(
            settings, job["name"], job["map"], job["seed"], job["values"], job["villagers"],
            lab=job["lab"],
        )  # fmt: skip
        start = {"map_key": map_key, "seed": job["seed"]}
    world.open_world(own, **start)
    simulations.set_open(sim_id, own)
    return sim_id


class _Answers:
    """Notices a model that answers nothing, so a run without one is not taken for a result."""

    def __init__(self) -> None:
        self._seen, self._dead = self._count(), 0

    def _count(self) -> tuple[int, int]:
        stats = get_llm_manager().stats()
        return stats["calls"], stats["ok"]

    def check(self) -> None:
        calls, ok = self._count()
        asked, answered = calls - self._seen[0], ok - self._seen[1]
        self._seen = (calls, ok)
        if asked:
            self._dead = 0 if answered else self._dead + 1
        if self._dead >= DEAD_HOURS and calls >= CALLS:
            raise RuntimeError("the model does not answer")


async def play(settings: Settings, job: dict[str, Any], *, hours: int,
               note: Callable[..., None], wanted: Callable[[], bool]) -> bool:  # fmt: skip
    """True when it was played to its end, false when it was stopped before."""
    note(sim_id=_open(settings, job))
    ready = ai.ready()
    if not ready["ready"]:
        raise RuntimeError(ready["why"])
    village, turns, answers = get_village_manager(), get_turn_manager(), _Answers()
    rounds.wire()
    await rounds.match_engine()
    village.set_paused(True)  # the clock plays only the steps asked for
    at = village.current_round()
    note(round=at)
    turns.start(0)
    if at < hours:
        turns.step(hours - at)
    try:
        while village.current_round() < hours and turns.ending() is None:
            if not wanted():
                return False
            await asyncio.sleep(TICK)
            if village.current_round() != at:
                at = village.current_round()
                note(round=at)
                answers.check()
        return True
    finally:
        await turns.stop()
        simulations.close()
