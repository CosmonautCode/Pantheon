"""Contracts for world tools and turns, shared by the tool, world, sim and turn domains.

A tool is ``async def name(ctx: RunContext[TurnRun], ...) -> str``. It returns plain text for
the model. It refuses by raising ``Refused("The Market is closed.")``: the text goes back to
the model, the call is recorded with ``refused=1`` and costs no village time.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field

__all__ = [
    "ANY_TURN",
    "FREE_REFUSALS",
    "REGULAR_ONLY",
    "Refused",
    "ToolDef",
    "TurnOver",
    "TurnRun",
    "TurnView",
]

ANY_TURN = frozenset(
    {"regular", "boost", "reaction", "conversation", "event_leader", "event_attendee"}
)
REGULAR_ONLY = frozenset({"regular", "boost"})
# A refused call (nobody of that name here, the shop is closed) gives its action back, so a
# wrong guess about the world does not use up the turn. The cap stops a turn that only guesses.
FREE_REFUSALS = 5


class Refused(Exception):
    """The world refuses a tool call. The message is shown to the model."""


class TurnOver(Exception):
    """The turn has no calls or village minutes left."""


@dataclass(frozen=True)
class TurnView:
    """What the gates need to know about the acting agent right now (built each turn)."""

    slug: str
    round: int
    kind: str
    place: str
    place_open: bool
    status: str = "awake"
    flags: frozenset[str] = frozenset()  # e.g. offer_waiting, in_conversation, skill:medicine
    banned: frozenset[str] = frozenset()  # tool names a law or ruling denies this agent


@dataclass(frozen=True)
class ToolDef:
    """A tool as its owning domain offers it."""

    func: Callable[..., Awaitable[str]]
    tier: str = "core"  # core, place, situational
    places: frozenset[str] = frozenset()  # place tools: where it works
    minutes: int = 2  # village minutes a successful call takes
    needs: frozenset[str] = frozenset()  # view flags that must all be present
    statuses: frozenset[str] = frozenset({"awake"})
    kinds: frozenset[str] = ANY_TURN
    free: bool = False  # costs no action (end_turn): a turn can always end
    later: Callable[..., Awaitable[str]] | None = None  # when the hour is too short: book it

    @property
    def name(self) -> str:
        return self.func.__name__


@dataclass
class TurnRun:
    """The deps every tool receives: who acts, where, and what is left of the turn."""

    slug: str
    round: int
    turn_id: int
    kind: str
    calls_left: int
    minutes_left: int
    place: str
    conversation_id: int | None = None
    ended: bool = False
    mood: str | None = None
    intention: str | None = None
    aimed: Counter[str] = field(default_factory=Counter)  # actions aimed at each agent
    events: list[int] = field(default_factory=list)  # world events this turn wrote
    published: int = 0  # how many of ``events`` the Viewer has already been sent
    refusals: int = 0  # refused calls whose action was given back (at most ``FREE_REFUSALS``)
    place_open: bool = True  # whether ``place`` is open now: a move sets it again
    shut: frozenset[str] = frozenset()  # places a law or a disaster closes this turn
    offered: frozenset[str] = frozenset()  # every tool the model may get this turn
    over: bool = False  # a call came after the end, or with no actions left: offer only the end
    walked: str = ""  # a walk a tool made on the way to someone: told with its result

    def spend(self, minutes: int) -> None:
        """Take village time. Raises ``Refused`` when the hour cannot hold it."""
        if minutes > self.minutes_left:
            raise Refused(
                f"That takes {minutes} minutes and only {self.minutes_left} are left this hour. "
                "End your turn and do it next hour."
            )
        self.minutes_left -= minutes

    def left(self) -> str:
        """What the turn still holds, told with each result."""
        if self.calls_left <= 0:
            return "(No actions left: call end_turn.)"
        return f"({self.calls_left} actions and {self.minutes_left} minutes left.)"

    def give_back(self) -> None:
        """Return the action of a refused call, up to ``FREE_REFUSALS`` times a turn."""
        if self.refusals < FREE_REFUSALS:
            self.refusals += 1
            self.calls_left += 1

    def take_call(self, free: bool = False) -> None:
        if free:
            return
        if self.ended:
            raise TurnOver("You already ended your turn.")
        if self.calls_left <= 0:
            raise TurnOver("You have no actions left this turn.")
        self.calls_left -= 1
