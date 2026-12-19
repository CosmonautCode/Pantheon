"""How tense the village is, from 0 to 100, out of what the game already measures. And for how long
nothing has happened that would be in the paper.
"""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies, events, town
from app.sim.ambition_service import get_ambition_manager
from app.sim.narrator_service.functions import news
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager

__all__ = ["now", "quiet_for"]

_LASTS = 24  # hours until an event weighs nothing
_WEIGHT = {
    "died": 25, "faded": 25, "killed": 20, "arson": 15, "place_destroyed": 15, "attacked": 10,
    "blackmailed": 8, "secret_out": 8, "stole": 7, "broke_in": 7, "punched": 6, "fainted": 5,
    "loan_defaulted": 5, "salary_unpaid": 4, "promise_broken": 4, "shoved": 3, "insulted": 1,
}  # fmt: skip
_HUNGRY = 25  # fullness below this


def now(round_no: int) -> int:
    recent = events.since(round_no - _LASTS, frozenset(_WEIGHT))
    score = sum(_WEIGHT[e["kind"]] * (1 - (round_no - e["round"]) / _LASTS) for e in recent)
    living, disasters = bodies.living(), get_disaster_manager()
    if living:
        score += 40 * sum(b.fullness < _HUNGRY for b in living) / len(living)
        score += 20 * sum(bool(b.sick) for b in living) / len(living)
    score += 15 * len(disasters.fires()) + (40 if disasters.zombies() else 0)
    score += min(15, 3 * len(get_economy_manager().upkeep_debts()))
    score += 4 * len(town.proposals("open")) + 3 * len(get_ambition_manager().clashes())
    return min(100, round(score))


def quiet_for(round_no: int) -> int:
    """Hours since the last thing worth a line in the paper (or since the world began)."""
    return round_no - (events.last_round_of(news.BIG) or 0)
