"""The drinks behind the Anchor's bar. They are counted, not carried: a guest's drink takes
one, and a shift at the Anchor puts more out until the bar is full. The Overseer sets the number
on the building's card. A save from before this starts with a full bar."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import world_state

__all__ = ["DRINK", "count", "pour", "refill", "set_count"]

DRINK = "drink"  # its name on the building's card and in the prices
_KEY = "tavern_drinks"


def count() -> int:
    return max(0, world_state.get_int(_KEY, int(defaults.TAVERN_DRINKS)))


def set_count(number: int) -> int:
    world_state.set_value(_KEY, max(0, int(number)))
    return count()


def pour() -> int:
    """Take one drink. Returns how many are left."""
    have = count()
    if have <= 0:
        raise Refused("The Anchor has no drinks left. A shift behind the bar puts more out.")
    return set_count(have - 1)


def refill() -> int:
    """One shift behind the bar. Returns how many drinks it put out."""
    have, full = count(), int(defaults.TAVERN_DRINKS)
    made = max(0, min(full - have, int(defaults.SHIFT_OUTPUT.get("tavern", 1))))
    set_count(have + made)
    return made
