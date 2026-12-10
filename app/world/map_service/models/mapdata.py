"""A map as plain data (plan 18): what the map editor edits and a library file holds.

``rows`` is the mask, one string per row: ``~`` sea, ``#`` land, ``w`` lake, ``.`` road.
``places`` gives each named place as ``[x, y, w, h]``; ``homes`` gives each house's top-left
corner (a house is 3 x 2). A map being drawn (a draft) may lack places and houses. The shape
is checked here; whether a map is complete and can be walked is checked by the map domain.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

__all__ = ["MAX_SIZE", "MIN_SIZE", "MapData", "MASK_CHARS"]

MIN_SIZE, MAX_SIZE = 16, 200
MASK_CHARS = frozenset("~#w.")


class MapData(BaseModel):
    key: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{0,39}(@[a-z0-9_-]{1,80})?$")
    label: str = Field(min_length=1, max_length=60)
    width: int = Field(ge=MIN_SIZE, le=MAX_SIZE)
    height: int = Field(ge=MIN_SIZE, le=MAX_SIZE)
    rows: list[str]
    places: dict[str, tuple[int, int, int, int]]
    homes: list[tuple[int, int]] = Field([], max_length=80)
    pier_dir: Literal["down", "left", "up", "right"] = "down"
    pier_length: int = Field(6, ge=2, le=20)
    tiles_per_minute: int = Field(4, ge=1, le=8)
    based_on: str | None = None
    builtin: bool = False

    @model_validator(mode="after")
    def _shape(self) -> MapData:
        if len(self.rows) != self.height or any(len(r) != self.width for r in self.rows):
            raise ValueError(f"the mask must be {self.width} wide and {self.height} tall")
        if any(set(r) - MASK_CHARS for r in self.rows):
            raise ValueError("the mask may hold only ~ # w and .")
        rects = [(k, *v) for k, v in self.places.items()] + [
            (f"house {n}", x, y, 3, 2) for n, (x, y) in enumerate(self.homes, start=1)
        ]
        for name, x, y, w, h in rects:
            if not (1 <= w <= 20 and 1 <= h <= 20):
                raise ValueError(f"{name} must be 1 to 20 tiles wide and tall")
            # One free row under a place for its door, and a row above for the door frame.
            if x < 0 or y < 1 or x + w > self.width or y + h + 1 > self.height:
                raise ValueError(f"{name} is outside the map")
        return self
