"""God tools that change the world itself: weather, building conditions, new items."""

from __future__ import annotations

from app.foundation.database_service.models import STATS
from app.foundation.database_service.repositories import custom_items, events
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = ["ACTIONS", "create_item", "list_items", "set_condition", "set_weather"]

ACTIONS = ("set_weather", "set_condition", "create_item")


def set_weather(round_no: int, key: str, hours: int, message: str) -> int:
    kind = key
    get_map_manager().set_weather(kind, round_no, hours)
    default = f"The weather turns: {get_map_manager().describe_weather(kind)}."
    return events.append(
        round_no,
        "weather_change",
        actor="overseer",
        text=message or default,
        data={"reach": "village", "kind": kind, "hours": hours},
    )


def set_condition(round_no: int, place: str, amount: int, message: str) -> int:
    value = amount
    key = get_map_manager().resolve(place)
    if key is None:
        raise ValueError(f"no place called {place}")
    get_village_manager().set_condition(key, value)
    name = get_map_manager().place(key).name
    text = message or get_village_manager().describe_condition(key, name)
    return events.append(
        round_no,
        "condition_change",
        actor="overseer",
        place=key,
        text=text,
        data={"reach": "village"},
    )


def create_item(
    round_no: int,
    name: str,
    price: int,
    about: str,
    effects: dict,
    target_effects: dict,
    consumed: bool,
    boat: bool,
    message: str,
) -> int:
    """A new kind of item; the harbour trader sells it when ``boat`` is true."""
    kind = "_".join(name.strip().lower().split())[:30]
    if not kind or not kind.replace("_", "").isalnum():
        raise ValueError("give the item a plain name")
    for found in (effects, target_effects):
        bad = set(found) - set(STATS)
        if bad:
            raise ValueError(f"effects can only change {', '.join(STATS)}")
    custom_items.save(kind, name.strip(), max(0, price), about.strip() or name, effects,
                      target_effects, consumed, boat)  # fmt: skip
    if not boat:
        return 0
    default = f"The harbour trader now brings {name.strip()} ({about.strip()}), at €{price}."
    return events.append(
        round_no,
        "trader_stock",
        actor="overseer",
        place="port",
        text=message or default,
        data={"reach": "village", "item": kind},
    )


def list_items() -> list[dict]:
    return custom_items.all_items()
