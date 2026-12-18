"""The places of the current island, as data. The island is chosen per simulation
(``select``): Halden, the Lemnos shape or Mancia. ``PLACES`` is updated in place, so every
module that holds it sees the current map.
"""

from __future__ import annotations

from app.world.map_service.functions import house_names
from app.world.map_service.functions.map_halden import HALDEN
from app.world.map_service.functions.map_lemnos import LEMNOS
from app.world.map_service.functions.map_mancia import MANCIA
from app.world.map_service.models.mapspec import MapSpec
from app.world.map_service.models.place import Place

__all__ = [
    "ISLAND", "MAPS", "PLACES", "current", "exists", "get", "height", "home_key", "keys", "kinds",
    "or_fallback", "resolve", "select", "width",
]  # fmt: skip

ISLAND = "Halden"
MAPS: dict[str, MapSpec] = {m.key: m for m in (HALDEN, LEMNOS, MANCIA)}
PLACES: dict[str, Place] = {}
_current: list[MapSpec] = [HALDEN]


def select(key: str) -> MapSpec:
    spec = MAPS.get(key)
    if spec is None:
        raise KeyError(f"no map called {key}")
    _current[0] = spec
    PLACES.clear()
    PLACES.update((p.key, p) for p in spec.places)
    return spec


def current() -> MapSpec:
    return _current[0]


def width() -> int:
    return _current[0].width


def height() -> int:
    return _current[0].height


def kinds() -> tuple[str, ...]:
    return tuple(dict.fromkeys(p.kind for p in PLACES.values()))


select("halden")


def keys() -> list[str]:
    return list(PLACES)


def exists(key: str) -> bool:
    """Doc 35: a map may leave out any place but the core ones."""
    return key in PLACES


# Where a villager goes when a place is missing (doc 35 section 2a): held at the Government
# Hall when there is no Watch House, revived on the Square when there is no Graveyard.
_FALLBACK = {"watch_house": "town_hall", "graveyard": "square", "clinic": "square"}


def or_fallback(key: str) -> str:
    """``key`` if the island has it, else the core place that stands in for it."""
    return key if key in PLACES else _FALLBACK.get(key, "square")


def get(key: str) -> Place | None:
    return PLACES.get(key)


def home_key(home: int) -> str:
    return f"home_{home}"


_ALIASES = {
    "kettle": "cafe", "the kettle": "cafe", "café": "cafe", "town square": "square",
    "hall": "town_hall", "government hall": "town_hall", "town hall": "town_hall",
    "watch house": "watch_house",
    "watch": "watch_house", "orchard": "farm", "garden": "park", "gate": "terminal",
    "the gate": "terminal", "newspaper": "press",
    "harbour": "port", "harbor": "port", "pier": "port", "quay": "port", "docks": "port",
    "dock": "port", "boat": "port", "tower": "terminal", "anchor": "tavern", "pub": "tavern",
    "inn": "tavern", "cemetery": "graveyard", "graves": "graveyard", "alley": "black_market",
    "back alley": "black_market", "vault": "bank",
    # The Statue of Themis keeps the key "terminal" (doc 23); the old names still lead there.
    "statue": "terminal", "themis": "terminal", "shrine": "terminal", "cape": "terminal",
    "stage": "square", "olive grove": "olive_grove", "olives": "olive_grove",
    "olive press": "olive_grove", "grove": "olive_grove",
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
    named = house_names.owner_of(wanted, PLACES)  # "Kodi's house" (the user's rule of 2026-12-18)
    if named:
        return named
    if _ALIASES.get(wanted) in PLACES:
        return _ALIASES[wanted]
    for place in PLACES.values():
        if wanted == place.name.lower().removeprefix("the ") or wanted == place.kind:
            return place.key
    return None
