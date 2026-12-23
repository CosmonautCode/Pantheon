"""Maps as plain data (plan 18): a built-in map turned into the editor's shape, and a map from
the library (or a simulation's own copy) turned into a ``MapSpec`` and registered beside the
built-in ones. Saving a map again under the same key clears the drawn grid and the distances.
"""

from __future__ import annotations

from app.world.map_service.functions import paths, places, tiles
from app.world.map_service.functions.map_common import (
    CORE_KEYS,
    OPTIONAL_KEYS,
    PLACE_KEYS,
    RETIRED_KEYS,
    build,
    describe,
)
from app.world.map_service.functions.map_halden import HALDEN
from app.world.map_service.models.mapdata import MapData
from app.world.map_service.models.mapspec import MapSpec

__all__ = [
    "BUILT_IN", "RETIRED", "blank", "kinds", "missing", "register", "spec_of", "to_data",
    "unregister",
]  # fmt: skip

BUILT_IN = frozenset(places.MAPS)  # the maps that ship with the game; read-only
# Maps no longer offered for new simulations or in the editor. They stay registered so that
# worlds made on them still open (and tests can keep using the small one).
RETIRED = frozenset({"halden"})


# The usual sizes that are not Halden's: the places it has no room for, and the Farm, which is
# big enough for its crops and a paddock for the animals.
_SIZES = {"farm": (14, 7), "radio_station": (4, 3), "helipad": (6, 5),
          "fire_station": (5, 4)}  # fmt: skip


def _mask(spec: MapSpec) -> list[str]:
    """The mask of any map: a traced map has one; a drawn one (Halden) is sampled."""
    if spec.mask:
        return [row.ljust(spec.width, "~")[: spec.width] for row in spec.mask[: spec.height]]
    rows = []
    for y in range(spec.height):
        row = ""
        for x in range(spec.width):
            land = spec.is_land(x, y)
            lake = land and spec.is_lake is not None and spec.is_lake(x, y)
            road = land and (y in spec.roads_y or x in spec.roads_x)
            row += "w" if lake else "." if road else "#" if land else "~"
        rows.append(row)
    return rows


def to_data(key: str) -> MapData:
    """Any registered map as data. Raises ``KeyError`` for an unknown key."""
    spec = places.MAPS[key]
    homes = [(p.x, p.y) for p in spec.places if p.kind == "home"]
    spots = {p.key: (p.x, p.y, p.w, p.h) for p in spec.places if p.kind != "home"}
    return MapData(
        key=key, label=spec.label, width=spec.width, height=spec.height, rows=_mask(spec),
        places=spots, homes=homes, pier_dir=spec.pier_dir, pier_length=spec.pier_length,
        tiles_per_minute=spec.tiles_per_minute, builtin=key in BUILT_IN,
    )  # fmt: skip


def kinds() -> list[dict]:
    """Every kind of building a map needs or may have, with its usual size (as on Halden), for
    the editor."""
    sizes = {p.key: (p.w, p.h) for p in HALDEN.places if p.kind != "home"} | _SIZES
    return [{"key": k, **describe(k), "w": sizes[k][0], "h": sizes[k][1],
             "optional": k not in CORE_KEYS} for k in PLACE_KEYS + OPTIONAL_KEYS]  # fmt: skip


def missing(data: MapData) -> list[str]:
    """The core places a map still lacks (a draft); empty when it is playable. Doc 35: the other
    places may be left out (the village can build them)."""
    return [k for k in CORE_KEYS if k not in data.places]


def blank(key: str, label: str, width: int, height: int) -> MapData:
    """A new map: all sea, no places yet."""
    return MapData(key=key, label=label, width=width, height=height,
                   rows=["~" * width] * height, places={}, homes=[])  # fmt: skip


def spec_of(data: MapData) -> MapSpec:
    """A playable map from data. Raises ``ValueError`` if a required place is missing."""
    known, spots = PLACE_KEYS + OPTIONAL_KEYS, {
        k: v for k, v in data.places.items() if k not in RETIRED_KEYS}
    lacking = missing(data)
    extra = [k for k in spots if k not in known and not k.startswith("site_")]
    if lacking or extra or not data.homes:
        raise ValueError(f"places missing: {lacking or 'none'}; unknown: {extra or 'none'}; "
                         f"houses: {len(data.homes)}")  # fmt: skip
    rows = tuple(data.rows)

    def at(x: int, y: int) -> str:
        return rows[y][x] if 0 <= y < data.height and 0 <= x < data.width else "~"

    return MapSpec(
        key=data.key, label=data.label, width=data.width, height=data.height,
        places=build(list(data.homes), spots), is_land=lambda x, y: at(x, y) != "~",
        roads_y=(), roads_x=(), pier_length=data.pier_length,
        tiles_per_minute=data.tiles_per_minute, mask=rows, pier_dir=data.pier_dir,
        is_lake=lambda x, y: at(x, y) == "w",
    )  # fmt: skip


def register(data: MapData) -> str:
    """Add (or replace) a map. A built-in map cannot be replaced. Returns the key."""
    if data.key in BUILT_IN:
        raise ValueError(f"{data.key} is a built-in map; duplicate it to edit it")
    places.MAPS[data.key] = spec_of(data)
    tiles.clear()
    paths.clear()
    if places.current().key == data.key:
        places.select(data.key)  # the open world follows the new version
    return data.key


def unregister(key: str) -> None:
    if key in BUILT_IN:
        raise ValueError(f"{key} is a built-in map")
    places.MAPS.pop(key, None)
