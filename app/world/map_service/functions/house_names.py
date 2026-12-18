"""A house is called after who lives there (the user's rule of 2026-12-18): "Kodi's House",
"Kodi & Waffles House", or "Empty House" when nobody does. The names follow the residents:
the village renames the houses every hour and when a world opens (``name_houses``). "house 3"
still finds a house, and so does "Kodi's house" when Kodi shares it (``owner_of``).
"""

from __future__ import annotations

from dataclasses import replace

from app.world.map_service.models.place import Place

__all__ = ["EMPTY", "label", "name_houses", "owner_of"]

EMPTY = "Empty House"
_SUFFIXES = ("'s house", "s house", "' house", " house", "'s home", "s home")


def label(names: list[str]) -> str:
    """The house's name from its residents' first names."""
    if not names:
        return EMPTY
    if len(names) == 1:
        return f"{names[0]}'s House"
    return f"{', '.join(names[:-1])} & {names[-1]} House"


def name_houses(found: dict[str, Place], residents: dict[int, list[str]]) -> None:
    """Rename each house in ``found`` (the island's places, changed in place) after its
    residents (``residents``: house number to first names)."""
    for key, place in list(found.items()):
        if place.kind != "home" or not key.removeprefix("home_").isdigit():
            continue
        name = label(residents.get(int(key.removeprefix("home_")), []))
        if place.name != name:
            found[key] = replace(place, name=name)


def _people(name: str) -> list[str]:
    """The first names in a house's name, lower case."""
    if name == EMPTY or not name.endswith(" House"):
        return []
    found = name.removesuffix(" House").removesuffix("'s").replace(" & ", ", ")
    return [n.strip().lower() for n in found.split(",") if n.strip()]


def owner_of(text: str, found: dict[str, Place]) -> str | None:
    """The house in ``found`` that ``text`` names ("kodi's house", "kodis house"), or None."""
    wanted = text.strip().lower().replace(" and ", " & ")
    if wanted.replace("'", "") == EMPTY.lower():
        return None
    for place in found.values():
        if place.kind == "home" and wanted.replace("'", "") == place.name.lower().replace("'", ""):
            return place.key
    owner = next((wanted.removesuffix(s) for s in _SUFFIXES if wanted.endswith(s)), None)
    if not owner:
        return None
    return next((p.key for p in found.values()
                 if p.kind == "home" and owner.strip() in _people(p.name)), None)  # fmt: skip
