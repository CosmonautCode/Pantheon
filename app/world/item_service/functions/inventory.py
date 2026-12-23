"""What agents carry and keep at home. Every change is checked here."""

from __future__ import annotations

from collections import Counter

from app import defaults
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import items
from app.world.item_service.functions import quality, shelf

__all__ = ["carried", "carry_limit", "check_room", "describe", "give", "grant", "take"]


def carried(slug: str, held_in: str = "hand") -> Counter[str]:
    return Counter(item["kind"] for item in items.held(slug, held_in))


def describe(slug: str, held_in: str = "hand") -> str:
    found = Counter(quality.label(i["kind"], i.get("quality")) for i in items.held(slug, held_in))
    return ", ".join(f"{n} {k}" if n > 1 else k for k, n in sorted(found.items())) or "nothing"


def carry_limit(slug: str) -> int:
    bonus = defaults.BACKPACK_CAPACITY if items.count(slug, "backpack") else 0
    return defaults.CARRY_LIMIT + bonus


def check_room(slug: str, kind: str) -> int:
    """How many more ``kind`` the hands can take. Refuses when there is no room."""
    if kind == "backpack" and items.count(slug, "backpack"):
        raise Refused("You already carry a backpack.")
    limit = carry_limit(slug)
    if kind == "backpack":
        limit += defaults.BACKPACK_CAPACITY
    room = limit - items.count(slug)
    if room <= 0:
        raise Refused(f"Your hands are full ({limit} items). Store or give something away first.")
    return room


def grant(slug: str, kind: str, count: int = 1, made: str = "plain") -> int:
    """Give new items to ``slug``. Refuses when the hands are full. Returns how many."""
    given = min(check_room(slug, kind), count)
    if kind == "backpack":
        given = min(given, 1)
    for _ in range(given):
        items.add(kind, slug, quality=made)
    return given


def take(slug: str, kind: str, held_in: str = "hand") -> int:
    """Remove one item of ``kind`` from ``slug``. Returns its id."""
    item_id = items.take_one(slug, kind, held_in)
    if item_id is None:
        raise Refused(
            f"You have no {kind}." + (shelf.hint(slug, kind) if held_in == "hand" else "")
        )
    return item_id


def give(giver: str, receiver: str, kind: str) -> None:
    if kind == "backpack" and items.count(receiver, "backpack"):
        raise Refused("They already carry a backpack.")
    limit = carry_limit(receiver)
    if kind == "backpack":
        limit += defaults.BACKPACK_CAPACITY
    if items.count(receiver) >= limit:
        raise Refused("Their hands are full.")
    item_id = take(giver, kind)
    items.move(item_id, receiver, "hand")
