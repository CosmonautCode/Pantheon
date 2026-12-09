"""A map's tiles and places for the New simulation preview, without changing the open world's
map: the map is selected, drawn and the previous one put back, all in one synchronous call."""

from __future__ import annotations

from typing import Any

from app.world.map_service.functions import places, tiles

__all__ = ["preview"]


def preview(key: str) -> dict[str, Any]:
    if key not in places.MAPS:
        raise KeyError(f"no map called {key}")
    before = places.current().key
    try:
        spec = places.select(key)
        grid = tiles.grid()
        found = [{"key": p.key, "name": p.name, "kind": p.kind, "x": p.x, "y": p.y, "w": p.w,
                  "h": p.h} for p in spec.places]  # fmt: skip
        return {"key": key, "label": spec.label, "width": spec.width, "height": spec.height,
                "grid": list(grid), "places": found}  # fmt: skip
    finally:
        places.select(before)
