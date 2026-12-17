"""The running world: one round after another at the chosen speed, pausable and steppable.

Module-level state: the loop task and a wake-up event. Pause and speed live in ``world.db``
so they survive a restart; ``wake`` makes a change apply at once.
"""

from __future__ import annotations

import asyncio
import logging
import time

from app.foundation.events_service import get_event_hub
from app.sim.turn_service.functions import alerts, ending, gate, scheduler
from app.world.village_service import get_village_manager

__all__ = ["is_running", "nudge", "reset", "start", "step", "stop", "wake"]

logger = logging.getLogger(__name__)
_task: asyncio.Task | None = None
_wake: asyncio.Event | None = None
_called = False  # ``wake`` was called: stop waiting (a ``nudge`` only plays the alerts)
_steps = 0
_default_speed = 240.0
EMPTY_PACE = 1.0  # seconds an hour at least when nobody lives here (no turn slows the clock)


def _event() -> asyncio.Event:
    global _wake
    if _wake is None:
        _wake = asyncio.Event()
    return _wake


def wake() -> None:
    global _called
    _called = True
    _event().set()
    gate.wake()


def nudge() -> None:
    """An alert waits: play it now if the world is between hours (no clock: nobody to wake)."""
    if _wake is not None:
        _wake.set()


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


async def _between_hours(gap: float) -> None:
    """Wait for the next hour, and play what cannot wait for it."""
    global _called
    _called, until = False, time.monotonic() + gap
    await asyncio.sleep(0)  # at top speed there is no gap: let the server answer all the same
    while not _called and not ending.active() and (left := until - time.monotonic()) > 0:
        if alerts.waiting():
            try:
                await scheduler.play_alerts()
            except Exception:  # noqa: BLE001 - log and keep the world alive
                logger.exception("An alert failed")
            continue
        if left > 1:
            get_event_hub().publish(
                "system.status", state="between_hours",
                text="The hour is played. The next one starts at the chosen speed.",
                until_ms=int((time.time() + left) * 1000),
            )  # fmt: skip
        await _sleep(left)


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
        if ending.deserted():
            gap = max(gap, EMPTY_PACE)
        await _between_hours(gap)


def start(default_speed: float) -> None:
    global _task, _default_speed
    _default_speed = default_speed
    if _task is None or _task.done():
        _task = asyncio.create_task(_loop(), name="village-clock")


async def stop() -> None:
    if _task is not None:
        _task.cancel()
        try:
            await _task
        except asyncio.CancelledError:
            pass
    reset()
    gate.reset()


def reset() -> None:
    global _task, _wake, _called, _steps
    _task, _wake, _called, _steps = None, None, False, 0


def is_running() -> bool:
    return _task is not None and not _task.done()
