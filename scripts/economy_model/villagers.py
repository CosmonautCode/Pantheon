"""The 17 villagers of the day-4 run, as the model sees them: a job, a place, cash and food."""

from __future__ import annotations

from dataclasses import dataclass, field

from app import defaults

__all__ = ["ROSTER", "Villager", "make_villagers"]

# slug: (job, place). Jobs: public (a public post, the salary), role (a public role, the role
# salary), producer (keeps what its shifts make), kettle, trader, banker, worker (hired), none.
ROSTER = {
    "mira": ("public", "clinic"), "odette": ("public", "library"),
    "agnes": ("public", "graveyard"), "rex": ("public", "watch_house"),
    "kodi": ("role", "workshop"), "waffles": ("role", "town_hall"), "moba": ("role", "park"),
    "jonas": ("producer", "farm"), "rosa": ("producer", "port"),
    "tilly": ("kettle", "cafe"), "silas": ("trader", "market"), "hugo": ("banker", "bank"),
    "finch": ("worker", "cafe"),
    "nell": ("none", "tavern"), "bram": ("none", "press"), "vince": ("none", "black_market"),
    "cyrus": ("none", ""),
}  # fmt: skip


@dataclass
class Villager:
    slug: str
    job: str
    place: str
    cash: float
    fullness: float
    health: float = 100.0
    food: dict = field(default_factory=dict)
    alive: bool = True
    died_day: int | None = None
    shifts: int = 0  # today
    earned: float = 0.0  # today, from work
    earned_yesterday: float = 0.0
    employer: str = ""  # today's employer for a hand, "treasury" for public works
    poor_days: int = 0  # days in a row under €5
    worst_poor_run: int = 0


def make_villagers(start_cash: int, start_fullness: int) -> dict[str, Villager]:
    found = {}
    for slug, (job, place) in ROSTER.items():
        food = {kind: 1 for kind in defaults.STARTING_FOOD}
        found[slug] = Villager(slug, job, place, float(start_cash), float(start_fullness),
                               food=food)  # fmt: skip
    return found
