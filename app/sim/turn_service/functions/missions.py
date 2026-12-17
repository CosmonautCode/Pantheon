"""The Mainland's helicopter missions in real time (doc 35 section 2c): while a world is open,
a step every couple of seconds (``disaster_service`` ``flights.tick``), between and during the
hours and while the world is paused, so help that was called comes and works while you watch. Only a
hunt for a villager stands still while the world is paused.

Module-level state: the task.
"""

from __future__ import annotations

import asyncio
import logging

from app.foundation.events_service import get_event_hub
from app.sim.turn_service.functions import gate, perceive
from app.world.disaster_service import get_disaster_manager
from app.world.village_service import get_village_manager

__all__ = ["EVERY", "start", "step", "stop"]

logger = logging.getLogger(__name__)
EVERY = 2.0  # seconds a step (flights.TICK)
_task: asyncio.Task | None = None


def step() -> bool:
    """One step of every mission. The map is told when anything changed."""
    round_no = get_village_manager().current_round()
    if not get_disaster_manager().mission_tick(round_no, gate.playing()):
        return False
    perceive.deliver_new()
    get_event_hub().publish("aid.moved", round=round_no)
    return True


async def _loop() -> None:
    while True:
        await asyncio.sleep(EVERY)
        try:
            step()
        except Exception:  # noqa: BLE001 - log and keep the missions going
            logger.exception("A helicopter mission step failed")


def start() -> None:
    global _task
    if _task is None or _task.done():
        _task = asyncio.create_task(_loop(), name="helicopter-missions")


async def stop() -> None:
    global _task
    if _task is not None:
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
    _task = None
