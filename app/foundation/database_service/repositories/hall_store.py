"""The Government Hall's store (the user's report of 2026-12-23): real items the village owns, so
they show on the hall's card like any building's stock. Altis's M16s are kept here, and so are
the construction material and parts of a cancelled building, for the next one."""

from __future__ import annotations

from app.foundation.database_service.repositories import items

__all__ = ["HALL", "STORE", "count", "put", "take"]

HALL, STORE = "town_hall", "store"  # the owner and ``held_in`` of the hall's items


def count(kind: str) -> int:
    return items.count(HALL, kind, STORE)


def put(kind: str, number: int) -> None:
    for _ in range(max(0, number)):
        items.add(kind, HALL, held_in=STORE)


def take(kind: str, number: int, to: str | None = None) -> int:
    """Take up to ``number`` of ``kind``: to ``to``'s hand, or used up when ``to`` is None.
    Returns how many."""
    taken = 0
    while taken < number:
        found = items.take_one(HALL, kind, STORE)
        if found is None:
            break
        items.move(found, to, "hand" if to else "gone")
        taken += 1
    return taken
