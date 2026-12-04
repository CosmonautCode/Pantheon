"""One island map as data: its size, places, coastline and roads."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from app.world.map_service.models.place import Place

__all__ = ["MapSpec"]


@dataclass(frozen=True)
class MapSpec:
    key: str
    label: str
    width: int
    height: int
    places: tuple[Place, ...]
    is_land: Callable[[int, int], bool]
    roads_y: tuple[int, ...]
    roads_x: tuple[int, ...]
    pier_length: int = 6
    tiles_per_minute: int = 2  # walking speed; bigger islands walk faster
    is_lake: Callable[[int, int], bool] | None = None  # fresh water inland (not walkable)
