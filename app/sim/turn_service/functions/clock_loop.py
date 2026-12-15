"""The running world: one round after another at the chosen speed, pausable and steppable.

Module-level state: the loop task and a wake-up event. Pause and speed live in ``world.db``
so they survive a restart; ``wake`` makes a change apply at once.
"""

from __future__ import annotations

import asyncio
import logging
import time

from app.foundation.events_service import get_event_hub
from app.sim.turn_service.functions import ending, gate, scheduler
from app.world.village_service import get_village_manager

__all__ = ["is_running", "start", "step", "stop", "wake"]

logger = logging.getLogger(__name__)
_task: asyncio.Task | None = None
_wake: asyncio.Event | None = None
_steps = 0
_default_speed = 240.0


def _event() -> asyncio.Event:
    global _wake
    if _wake is None:
        _wake = asyncio.Event()
    return _wake


def wake() -> None:
    _event().set()
    gate.wake()


def step(rounds: int = 1) -> None:
    """Play ``rounds`` rounds even while paused."""
    global _steps
    _steps += max(1, rounds)
    wake()


async def _sleep(seconds: float) -> None:
    event = _event()
    event.clear()
    try:
        await asyncio.wait_for(event.wait(), timeout=max(0.0, seconds))
    except TimeoutError:
        pass


async def _loop() -> None:
    global _steps
    village = get_village_manager()
    while True:
        if ending.active():  # an ended world plays nothing, not even a step (doc 34)
            _steps = 0
            get_event_hub().publish("system.status", state="ended",
                                    text="This world has ended.")  # fmt: skip
            await _sleep(3600)
            continue
        if village.is_paused() and _steps <= 0:
            get_event_hub().publish("system.status", state="paused",
                                    text="Paused. Press play, or step one hour.")  # fmt: skip
            await _sleep(3600)
            continue
        started = time.monotonic()
        gate.open_for_step(_steps > 0)
        try:
            await scheduler.run_round()
            ending.check(village.current_round() - 1)
        except Exception:  # noqa: BLE001 - log and keep the world alive
            logger.exception("A round failed")
        gate.open_for_step(False, active=False)
        if _steps > 0:
            _steps -= 1
            continue
        gap = village.speed(_default_speed) - (time.monotonic() - started)
        if gap > 1:
            get_event_hub().publish(
                "system.status", state="between_hours",
                text="The hour is played. The next one starts at the chosen speed.",
                until_ms=int((time.time() + gap) * 1000),
            )  # fmt: skip
        await _sleep(gap)


def start(default_speed: float) -> None:
    global _task, _default_speed
    _default_speed = default_speed
    if _task is None or _task.done():
        _task = asyncio.create_task(_loop(), name="village-clock")


async def stop() -> None:
    global _task, _wake, _steps
    if _task is not None:
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
    _task, _wake, _steps = None, None, 0
    gate.reset()


def is_running() -> bool:
    return _task is not None and not _task.done()
