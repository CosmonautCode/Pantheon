"""Watch the island (doc 35 section 6, Q6-2): after the world has ended, play hours quickly with
no villager turns and no model calls. Only the world moves: weather, wear, fires burning out,
the boat, and overgrowth. About 10 hours a second. It stops when every place is fully grown
over, when it is stopped, or when a villager lives again (the ending is cleared).

Module-level state: the task.
"""

from __future__ import annotations

import asyncio
import logging

from app.foundation.events_service import get_event_hub
from app.sim.turn_service.functions import ending
from app.world.disaster_service import get_disaster_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["PACE", "running", "start", "stop"]

logger = logging.getLogger(__name__)
PACE = 0.1  # seconds an hour
_task: asyncio.Task | None = None


def running() -> bool:
    return _task is not None and not _task.done()


def _all_grown() -> bool:
    village = get_village_manager()
    found = [village.overgrowth(p.key) for p in get_map_manager().places()]
    return bool(found) and min(found) >= 100


async def _play() -> None:
    village, disasters, hub = get_village_manager(), get_disaster_manager(), get_event_hub()
    while ending.active() and not _all_grown():
        round_no = village.advance()
        try:
            await village.on_round(round_no)
            await disasters.on_round(round_no)
        except Exception:  # noqa: BLE001 - log and keep the time-lapse going
            logger.exception("A time-lapse hour failed")
        hub.publish("round.timelapse", round=round_no)
        await asyncio.sleep(PACE)
    hub.publish("system.status", state="ended", text="The time-lapse has stopped.")


def start() -> bool:
    """Start it. False when the world has not ended (nothing to watch) or it already runs."""
    global _task
    if not ending.active() or running():
        return False
    _task = asyncio.create_task(_play(), name="timelapse")
    return True


async def stop() -> None:
    global _task
    if _task is not None:
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
    _task = None
