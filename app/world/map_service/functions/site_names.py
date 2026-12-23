"""A building site is called after what will stand there (the user's report of 2026-12-23).
Two sites were both "the building site", so villagers could not tell the Fire Station's from the
Radio Station's. The construction domain names each site ("the Fire Station building site") and
says what it is for in its blurb. ``resolve`` also finds a site by what it will become.
"""

from __future__ import annotations

from dataclasses import replace

from app.world.map_service.models.place import Place

__all__ = ["find", "name_sites"]


def name_sites(found: dict[str, Place], names: dict[str, tuple[str, str]]) -> None:
    """Rename each building site in ``found`` (changed in place). ``names``: site key to
    (name, blurb). A site not in ``names`` keeps its name."""
    for key, (name, blurb) in names.items():
        place = found.get(key)
        if place is None or place.kind != "site":
            continue
        if (place.name, place.blurb) != (name, blurb):
            found[key] = replace(place, name=name, blurb=blurb)


def find(wanted: str, found: dict[str, Place]) -> str | None:
    """The building site whose name holds ``wanted`` ("fire station", "building site")."""
    if len(wanted) < 4:
        return None
    return next((p.key for p in found.values()
                 if p.kind == "site" and wanted in p.name.lower()), None)  # fmt: skip
