"""The places of Halden, the island village (doc 02), as data: where, when open, what for.

Ten homes (one per villager) count as one kind of place, so there are 24 place keys and 15
kinds. Coordinates are tiles on the 48 x 32 map; the island fills most of it, the sea the
rest. ``door`` is where paths reach the place.
"""

from __future__ import annotations

from app.world.map_service.models.place import Place

__all__ = [
    "HEIGHT", "ISLAND", "KINDS", "PLACES", "WIDTH", "get", "home_key", "keys", "resolve",
]  # fmt: skip

WIDTH, HEIGHT = 48, 32
ISLAND = "Halden"


def _home(n: int) -> Place:
    row, col = divmod(n - 1, 5)
    return Place(f"home_{n}", f"House {n}", "home", 6 + col * 4, 4 + row * 4, 3, 2,
                 capacity=4, blurb="a whitewashed cottage: rest, sleep, privacy")  # fmt: skip


PLACES: dict[str, Place] = {
    p.key: p
    for p in (
        *(_home(n) for n in range(1, 11)),
        Place("library", "the Library", "library", 27, 4, 6, 3, hours=(8, 22),
              blurb="an old stone library: books, the island archive, study"),
        Place("press", "the Press", "press", 34, 4, 5, 3, hours=(8, 20),
              blurb="a cramped print shop that sets The Daily Gate"),
        Place("terminal", "the Terminal", "terminal", 40, 8, 4, 3,
              blurb="a green-lit tower on the north-east cliff, where the outside leaks in"),
        Place("cafe", "The Kettle (the cafe)", "cafe", 5, 13, 7, 3, hours=(6, 24),
              blurb="food, drink and gossip by the window"),
        Place("square", "the Town Square", "square", 16, 12, 10, 5, indoor=False,
              blurb="the cobbled heart of the island: notice board, well and stage"),
        Place("town_hall", "the Town Hall", "town_hall", 29, 12, 7, 4, hours=(8, 20),
              blurb="proposals, votes and the constitution"),
        Place("watch_house", "the Watch House", "watch_house", 38, 13, 6, 4,
              blurb="complaints, statements and rulings"),
        Place("pond", "the Pond", "pond", 5, 19, 5, 4, indoor=False,
              blurb="a quiet freshwater pond: fish, skip stones, talk without being overheard"),
        Place("market", "the Market", "market", 12, 20, 9, 3, indoor=False, hours=(8, 18),
              blurb="striped stalls selling what the island and the boat bring"),
        Place("clinic", "the Clinic", "clinic", 33, 19, 6, 3, capacity=6,
              blurb="treatment and health checks"),
        Place("workshop", "the Workshop", "workshop", 24, 19, 7, 3, hours=(8, 20),
              blurb="craft, repair and paid work"),
        Place("park", "the Park", "park", 14, 25, 8, 3, indoor=False,
              blurb="benches, wild flowers and a view of the sea"),
        Place("farm", "the Farm and Orchard", "farm", 4, 24, 9, 3, indoor=False, hours=(6, 20),
              blurb="terraced fields and apple trees: paid work and food"),
        Place("port", "the Harbour", "port", 25, 25, 8, 2, indoor=False,
              blurb="the stone quay and the wooden pier, where the supply boat docks"),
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
    "harbour": "port", "harbor": "port", "pier": "port", "quay": "port", "docks": "port",
    "dock": "port", "boat": "port", "tower": "terminal",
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
