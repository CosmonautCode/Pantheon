"""The walk hook (plan 31, D4): a villager who walks during a turn hands over the place lock.

The round's job runner (``sim/turn_service/functions/lanes.py``) sets the hook while a round
plays. ``go_to`` (world) calls ``cross`` before the body moves. With no hook, ``cross`` does
nothing, so the world needs no runner.

Module-level state: the hook.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

__all__ = ["Crossing", "cross", "set_hook"]

Crossing = Callable[[str, str, str], Awaitable[None]]  # (agent, from place, to place)
_hook: list[Crossing | None] = [None]


def set_hook(hook: Crossing | None) -> None:
    _hook[0] = hook


async def cross(slug: str, origin: str, target: str) -> None:
    """Wait until ``slug`` may stand at ``target``. Returns at once when no round runs."""
    hook = _hook[0]
    if hook is not None:
        await hook(slug, origin, target)
