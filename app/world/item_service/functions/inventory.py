"""What agents carry and keep at home. Every change is checked here."""

from __future__ import annotations

from collections import Counter

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import items
from app.world.item_service.functions import catalogue

__all__ = ["carried", "describe", "give", "grant", "take"]


def carried(slug: str, held_in: str = "hand") -> Counter[str]:
    return Counter(item["kind"] for item in items.held(slug, held_in))


def describe(slug: str, held_in: str = "hand") -> str:
    found = carried(slug, held_in)
    return ", ".join(f"{n} {k}" if n > 1 else k for k, n in sorted(found.items())) or "nothing"


def grant(slug: str, kind: str, count: int = 1) -> int:
    """Give new items to ``slug``. Refuses when the hands are full. Returns how many."""
    room = catalogue.CARRY_LIMIT - items.count(slug)
    if room <= 0:
        raise Refused("Your hands are full (10 items). Store or give something away first.")
    made = min(room, count)
    for _ in range(made):
        items.add(kind, slug)
    return made


def take(slug: str, kind: str, held_in: str = "hand") -> int:
    """Remove one item of ``kind`` from ``slug``. Returns its id."""
    item_id = items.take_one(slug, kind, held_in)
    if item_id is None:
        raise Refused(f"You have no {kind}.")
    return item_id


def give(giver: str, receiver: str, kind: str) -> None:
    item_id = take(giver, kind)
    if items.count(receiver) >= catalogue.CARRY_LIMIT:
        raise Refused("Their hands are full.")
    items.move(item_id, receiver, "hand")
