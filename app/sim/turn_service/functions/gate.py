"""The pause gate: checked before every turn, so pausing stops the world after the turn
that is running now, not at the end of the hour. A step (one hour while paused) opens it
for that hour only.

Module-level state: whether a stepped hour is being played, and a wake-up event.
"""

from __future__ import annotations

import asyncio

from app.foundation.events_service import get_event_hub
from app.world.village_service import get_village_manager

__all__ = ["holding", "open_for_step", "playing", "reset", "wait_if_paused", "wake"]

_stepping = False
_active = False  # only rounds played by the running clock wait; direct calls never do
_wake: asyncio.Event | None = None


def _event() -> asyncio.Event:
    global _wake
    if _wake is None:
        _wake = asyncio.Event()
    return _wake


def open_for_step(stepping: bool, active: bool = True) -> None:
    global _stepping, _active
    _stepping, _active = stepping, active


def wake() -> None:
    _event().set()


def reset() -> None:
    global _stepping, _wake, _active
    _stepping, _wake, _active = False, None, False


def holding() -> bool:
    """True while the running clock is held by the pause (a step plays through)."""
    return _active and get_village_manager().is_paused() and not _stepping


def playing() -> bool:
    """True when the world runs (or a stepped hour is being played)."""
    return _stepping or not get_village_manager().is_paused()


async def wait_if_paused() -> None:
    """Hold here while the world is paused (and no step is being played)."""
    village = get_village_manager()
    announced = False
    while _active and village.is_paused() and not _stepping:
        if not announced:
            get_event_hub().publish("system.status", state="paused",
                                    text="Paused. Press play, or step one hour.")  # fmt: skip
            announced = True
        event = _event()
        event.clear()
        try:
            await asyncio.wait_for(event.wait(), timeout=5)
        except TimeoutError:
            pass
