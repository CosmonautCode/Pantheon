"""The government a world starts with (plan 21), set once on day one from the New simulation
screen: the offices (governor, treasurer), up to two councillors and any starting laws. Left empty,
the village starts as before: no governor until one is elected, Waffles as treasurer."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import town, world_state
from app.world.governance_service.functions import council

__all__ = ["MAX_LAWS", "MAX_LAW_LENGTH", "seed"]

MAX_LAWS, MAX_LAW_LENGTH = 10, 300


def seed(round_no: int) -> None:
    """Once per world, and only into empty seats: a world that already has them keeps them."""
    if world_state.get("offices_seeded"):
        return
    living = set(agents.slugs())
    for office, slug in defaults.STARTING_OFFICES.items():
        if isinstance(slug, str) and slug in living and not town.holder(office):
            town.set_office(office, slug, round_no)
    if not council.members():
        chosen = [s for s in defaults.STARTING_COUNCIL if isinstance(s, str) and s in living]
        council.seat(list(dict.fromkeys(chosen))[: council.MAX_COUNCIL])
    if not town.active_laws():
        texts = [t.strip()[:MAX_LAW_LENGTH] for t in defaults.STARTING_LAWS if isinstance(t, str)]
        for text in [t for t in texts if t][:MAX_LAWS]:
            town.add_law(None, "law", text, {"founding": True}, round_no)
    world_state.set_value("offices_seeded", "1")
