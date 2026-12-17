"""The places every island has (names, hours, what they are for); each map only says where."""

from __future__ import annotations

import math

from app.world.map_service.models.place import Place

__all__ = [
    "BUILDABLE_KEYS", "CORE_KEYS", "OPTIONAL_KEYS", "PLACE_KEYS", "SITE", "build", "describe",
    "hash01", "wobble",
]  # fmt: skip

# key: (name, kind, indoor, hours, capacity, blurb). Most businesses close at 22:00; the Watch
# House, the Clinic (emergency care) and the open spaces never close.
_SPEC = {
    "library": ("the Library", True, (8, 22), None, "an old stone library: books, archive, study"),
    "press": ("the Press", True, (8, 22), None, "a cramped print shop that sets The Daily Gate"),
    "terminal": (  # the key stays (doc 23, D2): saves and saved maps keep working
        "the Statue of Themis",
        True,
        None,
        None,
        "a marble statue of Themis on a stone plinth on the cape: blindfolded, with scales and "
        "a sword. The air around it is very still",
    ),
    "cafe": ("The Kettle (the cafe)", True, (6, 20), None, "food, drink and gossip by the window"),
    "square": (
        "the Town Square",
        False,
        None,
        None,
        "the cobbled heart: notice board, well and stage",
    ),
    "town_hall": (
        "the Government Hall",
        True,
        (8, 22),
        None,
        "proposals, votes and the constitution",
    ),
    "watch_house": ("the Watch House", True, None, None, "complaints, statements and rulings"),
    "market": (
        "the Market",
        False,
        (7, 22),
        None,
        "striped stalls: what the island and boat bring",
    ),
    "clinic": ("the Clinic", True, None, 6, "treatment and health checks"),
    "workshop": ("the Workshop", True, (8, 22), None, "craft, repair and paid work"),
    "park": ("the Park", False, None, None, "benches, wild flowers and a view of the sea"),
    "farm": (
        "the Farm and Orchard",
        False,
        (6, 22),
        None,
        "fields and apple trees: paid work and food",
    ),
    "tavern": (
        "the Anchor (the tavern)",
        True,
        (12, 22),
        None,
        "a low-beamed tavern: drink, songs, fights",
    ),
    "bank": (
        "the Bank",
        True,
        (9, 22),
        None,
        "a stone bank with a vault: savings safe from thieves",
    ),
    "graveyard": ("the Graveyard", False, None, None, "old headstones under cypress trees"),
    "black_market": (
        "the Black Market",
        True,
        None,
        None,
        "a back-alley door: contraband, no questions",
    ),
    "port": ("the Harbour", False, None, None, "the quay and pier, where the supply boat docks"),
}


# Optional places a map may have once.
_OPTIONAL = {
    "olive_grove": (
        "the Olive Grove and Press",
        False,
        (6, 22),
        None,
        "silver olive trees and a stone press: olives and olive oil",
    ),
    # Doc 35: places the village can build (no built-in map has them).
    "radio_station": (
        "the Radio Station",
        True,
        (6, 22),
        None,
        "a lattice mast and a shack: order goods by radio for the next boat, call for aid",
    ),
    "helipad": ("the Helipad", False, None, None, "a concrete pad with an H for helicopters"),
    "fire_station": (
        "the Fire Station",
        True,
        None,
        None,
        "red brick, a wide door, buckets, a hand pump and a bell",
    ),
}
SITE = ("the building site", False, None, None, "a building site: pegs, string and a sign")
_ALL = {**_SPEC, **_OPTIONAL}

# The places of the built-in maps (the game's tools, jobs and rules name them).
PLACE_KEYS: tuple[str, ...] = tuple(_SPEC)
OPTIONAL_KEYS: tuple[str, ...] = tuple(_OPTIONAL)
# Doc 35 section 2a: a map must have these (food, government, a meeting place; and houses). Every
# other place may be left out, and the village may build it later.
CORE_KEYS: tuple[str, ...] = ("square", "port", "town_hall", "market", "farm")
BUILDABLE_KEYS: tuple[str, ...] = tuple(
    k for k in (*PLACE_KEYS, *OPTIONAL_KEYS) if k not in CORE_KEYS
)


def describe(key: str) -> dict:
    """A place kind's name, what it is for, and whether it is indoors."""
    name, indoor, hours, _capacity, blurb = _ALL[key]
    return {"name": name, "blurb": blurb, "indoor": indoor, "hours": hours}


def build(homes: list[tuple[int, int]], spots: dict[str, tuple[int, int, int, int]]) -> tuple:
    found = [
        Place(
            f"home_{n}",
            f"House {n}",
            "home",
            x,
            y,
            3,
            2,
            capacity=4,
            blurb="a whitewashed cottage: rest, sleep, privacy",
        )
        for n, (x, y) in enumerate(homes, start=1)
    ]
    for key, (x, y, w, h) in spots.items():
        site = key.startswith("site_")  # doc 35: a building site while something is built
        name, indoor, hours, capacity, blurb = SITE if site else _ALL[key]
        found.append(
            Place(
                key,
                name,
                "site" if site else key,
                x,
                y,
                w,
                h,
                indoor=indoor,
                hours=hours,
                capacity=capacity,
                blurb=blurb,
            )
        )
    return tuple(found)


def hash01(x: int, y: int) -> float:
    h = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return (h ^ (h >> 16)) / 0xFFFFFFFF


def wobble(x: int, y: int) -> float:
    return 0.09 * math.sin(x * 0.7) + 0.07 * math.cos(y * 0.9 + x * 0.3)
