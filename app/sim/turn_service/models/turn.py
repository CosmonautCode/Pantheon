"""What the turn engine prepares for a turn and what a turn returns."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.foundation.common_service.models.tools import TurnView

__all__ = ["Prepared", "TurnOutcome"]


@dataclass
class Prepared:
    """Everything the pipeline needs to build the prompt (steps 2 to 4)."""

    view: TurnView
    where: str
    who: str | None
    who_slugs: set[str]
    recently: list[str]
    last_observation_id: int | None
    tools_text: str
    todo: list[str] = field(default_factory=list)
    laws: list[str] = field(default_factory=list)
    query: str = ""


@dataclass(frozen=True)
class TurnOutcome:
    slug: str
    kind: str
    turn_id: int | None
    status: str  # done, error, skipped
    events: tuple[int, ...] = ()
    error: str | None = None
