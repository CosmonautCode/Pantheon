"""What a scenario can measure: each a whole number about the village as it is now."""

from __future__ import annotations

from collections.abc import Callable

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import (
    bodies,
    events,
    justice,
    relationships,
    world_state,
)
from app.sim.scenario_service.models import Condition
from app.world.economy_service import get_economy_manager
from app.world.governance_service import get_governance_manager

__all__ = ["LABELS", "OPS", "met", "value", "words"]

OPS: dict[str, Callable[[int, int], bool]] = {
    ">=": lambda a, b: a >= b, "<=": lambda a, b: a <= b, ">": lambda a, b: a > b,
    "<": lambda a, b: a < b, "==": lambda a, b: a == b,
}  # fmt: skip
_OP_WORDS = {">=": "at least", "<=": "at most", ">": "more than", "<": "less than", "==": "exactly"}

LABELS = {
    "living": "Villagers alive", "deaths": "Deaths", "sick": "Sick villagers",
    "zombies": "Zombies", "treasury": "Treasury, €", "cash": "Average cash, €",
    "mood": "Average mood", "fullness": "Average fullness", "free_votes": "Free elections (1 or 0)",
    "open_crimes": "Crimes not answered", "bond": "Feeling between the two sides",
    "day": "Village day",
}  # fmt: skip


def _islanders() -> list:
    return [b for b in bodies.living() if not agents.is_player(b.slug)
            and b.status not in ("away", "zombie")]  # fmt: skip


def _mean(values: list[int]) -> int:
    return round(sum(values) / len(values)) if values else 0


def _bond(groups: list[list[str]]) -> int:
    """How the two sides feel about each other, -100 to 100, of those still alive."""
    if len(groups) != 2:
        return 0
    living = {b.slug for b in _islanders()}
    sides = [[s for s in side if s in living] for side in groups]
    felt = []
    for mine, theirs in (sides, sides[::-1]):
        for slug in mine:
            with agents.use(slug):
                felt += [(relationships.get(other) or {}).get("feeling", 0) for other in theirs]
    return _mean(felt)


def value(metric: str, groups: list[list[str]] | None = None) -> int:
    """Raises ``ValueError`` for a measure there is none of."""
    if metric not in LABELS:
        raise ValueError(f"a goal measures one of {', '.join(LABELS)}")
    if metric == "bond":
        return _bond(groups or [])
    if metric == "deaths":
        counts = events.count_by_kind()
        return counts.get("died", 0) + counts.get("faded", 0)
    if metric == "zombies":
        return sum(1 for b in bodies.all_bodies() if b.status == "zombie")
    if metric == "treasury":
        return get_economy_manager().treasury()
    if metric == "free_votes":
        politics = get_governance_manager().politics(world_state.get_int("round", 0))
        return int(politics["regime"] == "democracy")
    if metric == "open_crimes":
        return len(justice.complaints("reported"))
    if metric == "day":
        return village_time.day_of(world_state.get_int("round", 0))
    here = _islanders()
    if metric == "living":
        return len(here)
    if metric == "sick":
        return sum(1 for b in here if b.sick)
    if metric == "cash":
        return _mean([b.credits for b in here])
    return _mean([getattr(b, metric) for b in here])


def met(condition: Condition) -> bool:
    return OPS[condition.op](value(condition.metric, condition.groups), condition.value)


def words(condition: Condition) -> str:
    """"Villagers alive: at least 6"."""
    label = LABELS.get(condition.metric, condition.metric)
    if condition.metric == "free_votes":
        return "Free elections are back" if condition.value else "No free elections"
    return f"{label}: {_OP_WORDS[condition.op]} {condition.value}"
