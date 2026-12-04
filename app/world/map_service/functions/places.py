"""The places of the village (doc 02) as data: where they are, when they open, what they are.

Ten homes (one per villager) count as one kind of place, so there are 23 place keys and 14
kinds. Coordinates are tiles on the 48 x 32 map; ``door`` is where paths reach the place.
"""

from __future__ import annotations

from app.world.map_service.models.place import Place

__all__ = ["HEIGHT", "KINDS", "PLACES", "WIDTH", "get", "home_key", "keys", "resolve"]

WIDTH, HEIGHT = 48, 32


def _home(n: int) -> Place:
    row, col = divmod(n - 1, 5)
    return Place(f"home_{n}", f"House {n}", "home", 1 + col * 4, 1 + row * 4, 3, 2,
                 capacity=4, blurb="a cottage: rest, sleep, privacy, storage")  # fmt: skip


PLACES: dict[str, Place] = {
    p.key: p
    for p in (
        *(_home(n) for n in range(1, 11)),
        Place("library", "the Library", "library", 23, 1, 6, 3, hours=(8, 22),
              blurb="books, the archive, study"),
        Place("press", "the Press", "press", 31, 1, 5, 3, hours=(8, 20),
              blurb="articles and the daily newspaper"),
        Place("terminal", "the Terminal", "terminal", 41, 1, 5, 3,
              blurb="the gate at the edge of the village, where the outside leaks in"),
        Place("cafe", "The Kettle (the cafe)", "cafe", 3, 11, 7, 3, hours=(6, 24),
              blurb="food, drink and gossip"),
        Place("square", "the Town Square", "square", 16, 11, 10, 6, indoor=False,
              blurb="the public heart: notice board, well and stage"),
        Place("town_hall", "the Town Hall", "town_hall", 29, 11, 7, 4, hours=(8, 20),
              blurb="proposals, votes and the constitution"),
        Place("watch_house", "the Watch House", "watch_house", 40, 13, 6, 4,
              blurb="complaints, statements and rulings"),
        Place("pond", "the Pond", "pond", 0, 18, 6, 5, indoor=False,
              blurb="quiet water: fish, skip stones, talk without being overheard"),
        Place("market", "the Market", "market", 8, 19, 9, 3, indoor=False, hours=(8, 18),
              blurb="stalls: buy and sell goods"),
        Place("clinic", "the Clinic", "clinic", 32, 19, 6, 3, capacity=6,
              blurb="treatment and health checks"),
        Place("workshop", "the Workshop", "workshop", 24, 20, 7, 3, hours=(8, 20),
              blurb="craft, repair and paid work"),
        Place("park", "the Park", "park", 17, 25, 9, 4, indoor=False,
              blurb="benches, flowers and calm"),
        Place("farm", "the Farm and Orchard", "farm", 2, 26, 13, 4, indoor=False, hours=(6, 20),
              blurb="paid field work and food"),
    )
}  # fmt: skip
KINDS = tuple(dict.fromkeys(p.kind for p in PLACES.values()))


def keys() -> list[str]:
    return list(PLACES)


def get(key: str) -> Place | None:
    return PLACES.get(key)


def home_key(home: int) -> str:
    return f"home_{home}"


_ALIASES = {
    "kettle": "cafe", "the kettle": "cafe", "café": "cafe", "town square": "square",
    "hall": "town_hall", "town hall": "town_hall", "watch house": "watch_house",
    "watch": "watch_house", "orchard": "farm", "garden": "park", "river": "pond",
    "riverside": "pond", "gate": "terminal", "the gate": "terminal", "newspaper": "press",
}  # fmt: skip


def resolve(text: str, own_home: int | None = None) -> str | None:
    """A place key from what a villager calls it: "the cafe", "home", "house 3"."""
    wanted = text.strip().lower().removeprefix("the ").strip()
    if wanted in ("home", "my home", "my house", "house") and own_home:
        return home_key(own_home)
    for prefix in ("house ", "home ", "home_", "cottage "):
        if wanted.startswith(prefix) and wanted[len(prefix) :].strip().isdigit():
            key = home_key(int(wanted[len(prefix) :]))
            return key if key in PLACES else None
    if wanted in PLACES:
        return wanted
    if wanted in _ALIASES:
        return _ALIASES[wanted]
    for place in PLACES.values():
        if wanted == place.name.lower().removeprefix("the ") or wanted == place.kind:
            return place.key
    return None
