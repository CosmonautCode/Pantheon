"""Alerts: someone must hear something and act on it now, not at their next turn (doc 35: the
governor, when the Overseer sends aid). Each alert is a reaction turn that goes before every
turn still waiting: the runner takes it during an hour (``lanes.py``), and the clock plays it
between hours (``clock_loop.py``). While the world is paused it waits, as every turn does.

Module-level state: the alerts not played yet.
"""

from __future__ import annotations

__all__ = ["add", "reset", "take", "waiting"]

_waiting: list[tuple[str, str, list[dict]]] = []  # (villager, turn kind, trigger)


def add(slug: str, text: str) -> None:
    """Alert ``slug``. News that comes before the turn is played joins the same turn."""
    for who, _kind, trigger in _waiting:
        if who == slug:
            trigger.append({"text": text})
            return
    _waiting.append((slug, "reaction", [{"text": text}]))


def waiting() -> bool:
    return bool(_waiting)


def take() -> list[tuple[str, str, list[dict]]]:
    found = list(_waiting)
    _waiting.clear()
    return found


def reset() -> None:
    _waiting.clear()
