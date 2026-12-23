"""Which agent the current work belongs to. Adapted from HyenaBot's ``bots.py`` (plan 11).

Every entry point sets the agent: a turn, a background job, a Desk request. The value is a
``ContextVar``, so ``asyncio`` copies it into every task started inside.

``PerAgent`` is the one way to keep module-level state per agent. With no current agent it
raises ``NoAgentSelected`` (fail closed): a forgotten entry point fails loudly instead of
writing into another agent's data.
"""

from __future__ import annotations

import functools
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Generic, ParamSpec, TypeVar

__all__ = [
    "AgentProfile",
    "NoAgentSelected",
    "PLAYER",
    "PerAgent",
    "bound",
    "current",
    "current_or_none",
    "forget",
    "is_player",
    "name_of",
    "profile",
    "profiles",
    "register",
    "reset_all",
    "slug_for",
    "slugs",
    "use",
]

T = TypeVar("T")
P = ParamSpec("P")
R = TypeVar("R")

# The user's own villager (plan 27). One per simulation. It never gets a model turn.
PLAYER = "player"

_current: ContextVar[str | None] = ContextVar("agent", default=None)


class NoAgentSelected(RuntimeError):
    """Work that needs an agent ran outside ``agents.use``."""


@dataclass(frozen=True)
class AgentProfile:
    """What the running code needs to know about one villager (from ``registry.db``)."""

    slug: str
    name: str
    role: str = ""
    home: int = 0
    colour: str = "#8fbf8f"
    persona: str = ""
    temperament: str = ""
    skills: dict[str, int] = field(default_factory=dict)
    model: str | None = None  # D3: a villager's own model; None means the default
    workplace: str = ""  # plan 37: the place key they start work at ("" none)
    ambition: dict | None = None  # plan 39: {kind, target, amount, why}; None: they choose


_profiles: dict[str, AgentProfile] = {}


def current() -> str:
    slug = _current.get()
    if slug is None:
        raise NoAgentSelected("no agent is selected for this work (use agents.use(slug))")
    return slug


def current_or_none() -> str | None:
    return _current.get()


@contextmanager
def use(slug: str) -> Iterator[str]:
    """Run the block as ``slug``. Nested blocks restore the outer agent on exit."""
    token = _current.set(slug)
    try:
        yield slug
    finally:
        _current.reset(token)


def bound(fn: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
    """Wrap an async callback so it always runs as the agent that is current now."""
    slug = current()

    @functools.wraps(fn)
    async def run(*args: P.args, **kwargs: P.kwargs) -> R:
        with use(slug):
            return await fn(*args, **kwargs)

    return run


def register(items: list[AgentProfile]) -> None:
    _profiles.clear()
    _profiles.update((p.slug, p) for p in items)


def profiles() -> list[AgentProfile]:
    return list(_profiles.values())


def slugs() -> list[str]:
    return list(_profiles)


def profile(slug: str | None = None) -> AgentProfile:
    """The current agent's profile, or ``slug``'s. Unknown agents get a bare profile."""
    slug = slug or current()
    return _profiles.get(slug) or AgentProfile(slug=slug, name=slug)


def is_player(slug: str | None) -> bool:
    return slug == PLAYER


def name_of(slug: str | None) -> str:
    if slug is None:
        return "someone"
    if slug == "overseer":  # villagers never hear the word Overseer (doc 23)
        return "the shimmering figure"
    return profile(slug).name


def slug_for(name: str) -> str | None:
    """Find an agent by slug, full name or first name (case does not matter)."""
    wanted = name.strip().lower()
    for item in _profiles.values():
        if wanted in (item.slug, item.name.lower(), item.name.split()[0].lower()):
            return item.slug
    return None


class PerAgent(Generic[T]):
    """One value per agent, made by ``factory`` on first use."""

    _all: list[PerAgent[Any]] = []

    def __init__(self, factory: Callable[[], T]):
        self._factory = factory
        self._values: dict[str, T] = {}
        PerAgent._all.append(self)

    def get(self) -> T:
        slug = current()
        if slug not in self._values:
            self._values[slug] = self._factory()
        return self._values[slug]

    def set(self, value: T) -> None:
        self._values[current()] = value

    def peek(self, slug: str) -> T | None:
        return self._values.get(slug)

    def items(self) -> list[tuple[str, T]]:
        return list(self._values.items())

    def drop(self, slug: str) -> None:
        self._values.pop(slug, None)

    def reset(self) -> None:
        self._values.clear()


def forget(slug: str) -> None:
    for store in PerAgent._all:
        store.drop(slug)
    _profiles.pop(slug, None)


def reset_all() -> None:
    """Forget all per-agent state and the agent list (tests)."""
    for store in PerAgent._all:
        store.reset()
    _profiles.clear()
