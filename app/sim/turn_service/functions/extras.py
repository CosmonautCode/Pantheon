"""Hooks other domains add to a turn's view: flags, closures, bans, to-dos and laws.

Module-level state: providers registered by the composition root. The turn engine stays
ignorant of offers, offices and laws; each domain that has them registers a provider.
"""

from __future__ import annotations

from collections.abc import Callable

from app.foundation.common_service.models.tools import TurnRun

__all__ = [
    "add_provider",
    "banned",
    "closed_places",
    "flags",
    "laws",
    "reset",
    "todo",
]

_flags: list[Callable[[TurnRun], set[str]]] = []
_banned: list[Callable[[str], set[str]]] = []
_closed: list[Callable[[], set[str]]] = []
_todo: list[Callable[[str], list[str]]] = []
_laws: list[Callable[[], list[str]]] = []


def add_provider(
    *,
    flags: Callable[[TurnRun], set[str]] | None = None,
    banned: Callable[[str], set[str]] | None = None,
    closed: Callable[[], set[str]] | None = None,
    todo: Callable[[str], list[str]] | None = None,
    laws: Callable[[], list[str]] | None = None,
) -> None:
    for store, fn in ((_flags, flags), (_banned, banned), (_closed, closed), (_todo, todo),
                      (_laws, laws)):  # fmt: skip
        if fn is not None:
            store.append(fn)  # type: ignore[arg-type]


def reset() -> None:
    for store in (_flags, _banned, _closed, _todo, _laws):
        store.clear()


def flags(run: TurnRun) -> set[str]:
    return set().union(*(fn(run) for fn in _flags)) if _flags else set()


def banned(slug: str) -> set[str]:
    return set().union(*(fn(slug) for fn in _banned)) if _banned else set()


def closed_places() -> frozenset[str]:
    return frozenset(set().union(*(fn() for fn in _closed))) if _closed else frozenset()


def todo(slug: str) -> list[str]:
    return [line for fn in _todo for line in fn(slug)]


def laws() -> list[str]:
    return [line for fn in _laws for line in fn()]
