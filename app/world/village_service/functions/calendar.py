"""The weekly calendar (plan 14 E17). Day 1 is a Monday. Fixed daytime events give the village
a reason to gather by day and sleep at night; the Clerk announces each one that morning."""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import bodies, events
from app.world.village_service.functions import market

__all__ = ["EVENTS", "WEEKDAYS", "active", "on_round", "today", "todo", "weekday"]

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
EVENTS = {  # weekday: (name, place, from hour, to hour, what it gives)
    "Wednesday": (
        "Town meeting",
        "town_hall",
        18,
        20,
        "the mayor reports and proposals are read out; social +3 for those there",
    ),
    "Friday": ("Tavern night", "tavern", 19, 23, "drinks half price, songs; social +5"),
    "Saturday": ("Market day", "market", 9, 14, "full stalls and prices 20% lower"),
    "Sunday": ("Remembrance", "graveyard", 11, 12, "a gathering for the dead; mood +5, social +5"),
}
_BONUS = {
    "Town meeting": {"social": 3},
    "Tavern night": {"social": 5},
    "Remembrance": {"mood": 5, "social": 5},
}


def weekday(round_no: int) -> str:
    return WEEKDAYS[(village_time.day_of(round_no) - 1) % 7]


def today(round_no: int) -> tuple | None:
    return EVENTS.get(weekday(round_no))


def active(name: str, round_no: int) -> bool:
    found = today(round_no)
    return bool(
        found and found[0] == name and found[2] <= village_time.hour_of(round_no) < found[3]
    )


def on_round(round_no: int) -> None:
    found = today(round_no)
    if not found:
        return
    name, place, start, end, what = found
    hour = village_time.hour_of(round_no)
    if hour == 7:
        events.append(
            round_no,
            "calendar",
            actor="clerk",
            place=place,
            text=f"The Clerk reminds everyone: today is {name}, {start:02d}:00 to "
            f"{end:02d}:00 ({what}).",
            data={"reach": "village"},
        )
    if name == "Market day" and hour == start:
        stock = market.stock()
        market.set_stock({k: max(n, stock.get(k, 0)) for k, n in market.START_STOCK.items()})
    if name in _BONUS and hour == end - 1:
        for body in bodies.at_place(place):
            if body.status == "awake":
                bodies.add_stats(body.slug, **_BONUS[name])


def todo(round_no: int) -> list[str]:
    found = today(round_no)
    if not found or village_time.hour_of(round_no) >= found[3]:
        return []
    name, place, start, end, what = found
    return [
        f"Today is {name} at the {place.replace('_', ' ')}, {start:02d}:00 to {end:02d}:00: {what}."
    ]
