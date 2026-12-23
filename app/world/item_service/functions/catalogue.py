"""Every item kind (doc 04): what eating or using it does, its market price, the recipes."""

from __future__ import annotations

from dataclasses import dataclass, field

from app.foundation.database_service.repositories import custom_items, town

__all__ = [
    "ITEMS",
    "RECIPES",
    "Item",
    "all_kinds",
    "delete_custom",
    "get",
    "is_food",
    "normalise",
    "recipes",
]


@dataclass(frozen=True)
class Item:
    kind: str
    price: int
    about: str
    eat: dict[str, int] = field(default_factory=dict)  # stat changes when eaten or used
    cures: bool = False
    target: dict[str, int] = field(default_factory=dict)  # used on someone else (custom)
    consumed: bool = True
    custom: bool = False


ITEMS: dict[str, Item] = {
    i.kind: i
    for i in (
        Item("bread", 2, "a loaf", {"fullness": 18}),
        Item("apple", 1, "a crisp apple", {"fullness": 10, "mood": 1}),
        Item("fish", 3, "a fresh fish", {"fullness": 25}),
        Item("milk", 2, "a jug of goat's milk", {"fullness": 15, "health": 1}),  # plan 39
        Item("egg", 2, "a fresh egg", {"fullness": 12}),
        Item("stew", 4, "a bowl of stew", {"fullness": 40, "health": 2, "energy": 4, "warmth": 20}),
        Item("tea", 1, "a cup of tea", {"energy": 5, "mood": 3, "warmth": 10}),
        Item("flour", 1, "a bag of flour: bake bread with it at home"),
        Item(
            "vegetables",
            1,
            "fresh vegetables: cook soup or stew with them at home",
            {"fullness": 5},
        ),
        Item("soup", 3, "a pot of vegetable soup", {"fullness": 30, "health": 1, "warmth": 20}),
        Item("flowers", 1, "a bunch of wild flowers (a nice gift)"),
        Item("medicine", 5, "medicine", {"health": 10}, cures=True),
        Item("book", 3, "a book"),
        Item("backpack", 12, "a sturdy pack that raises your carrying limit to 15 items"),
        Item("parts", 3, "useful parts for building"),
        Item("olives", 1, "a handful of island olives", {"fullness": 6, "mood": 1}),
        Item("olive_oil", 4, "a flask of olive oil from the island's press: the boat buys it"),
        Item(
            "golf_club",
            6,
            "a golf club: swing it anywhere for fun",
            {"mood": 5, "energy": -1},
            consumed=False,
        ),
        Item(
            "construction_material",
            4,
            "construction material (planks, stone, mortar): repairs buildings and houses",
        ),
        Item("firewood", 1, "a log for the fire: a house burns two a day in winter"),
        Item("coat", 8, "a thick winter coat: you lose warmth half as fast outdoors"),
        Item("lantern", 6, "a lantern"),
        Item("chair", 8, "a sturdy chair"),
        Item("toolkit", 6, "a toolkit"),
        Item("gift_box", 5, "a pretty gift box"),
        Item("painting", 8, "a painting of the village"),
        # Doc 35: fire. A lighter starts one (arson is a crime); buckets of water put one out.
        Item("lighter", 4, "a lighter: it can start a fire (arson is a crime)", consumed=False),
        Item("bucket", 2, "an empty bucket: fill it with water to fight a fire"),
        Item("bucket_of_water", 0, "a bucket of water: throw it on a fire (douse_fire)"),
    )
}
RECIPES: dict[str, dict[str, int]] = {
    "bucket": {"parts": 1},
    "chair": {"parts": 2},
    "lantern": {"parts": 1},
    "toolkit": {"parts": 3},
    "gift_box": {"flowers": 1, "parts": 1},
    "painting": {"flowers": 2},
}


def _voted() -> dict[str, dict[str, int]]:
    """Recipes the village voted in (decision D7): declarative, never code."""
    return {
        law["data"]["item"]: law["data"]["parts"]
        for law in town.active_laws()
        if law["kind"] == "recipe" and law["data"].get("item")
    }


def recipes() -> dict[str, dict[str, int]]:
    return {**RECIPES, **_voted()}


def normalise(text: str) -> str:
    word = text.strip().lower().replace(" ", "_").removeprefix("a_").removeprefix("an_")
    return word[:-1] if word.endswith("s") and word[:-1] in ITEMS else word


def get(text: str) -> Item | None:
    kind = normalise(text)
    if kind in ITEMS:
        return ITEMS[kind]
    if kind in _voted():
        return Item(kind, 5, f"a {kind.replace('_', ' ')} (a village recipe)")
    found = custom_items.get(kind)
    if found:
        return Item(
            kind, found["price"], found["about"], found["effects"],
            target=found["target_effects"], consumed=found["consumed"], custom=True,
        )  # fmt: skip
    return None


def is_food(text: str) -> bool:
    item = get(text)
    return item is not None and item.eat.get("fullness", 0) > 0


def all_kinds() -> list[dict]:
    """Every item kind: the built-in ones and the Overseer's own."""
    found = [{"kind": i.kind, "price": i.price, "about": i.about, "custom": False}
             for i in ITEMS.values()]  # fmt: skip
    found += [{"kind": c["kind"], "price": c["price"], "about": c["about"], "custom": True}
              for c in custom_items.all_items()]  # fmt: skip
    return found


def delete_custom(kind: str) -> bool:
    """Built-in kinds stay; an Overseer kind goes, with every one of it in the world."""
    return kind not in ITEMS and custom_items.delete(kind)
