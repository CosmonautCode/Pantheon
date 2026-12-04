"""A place of the village as data."""

from __future__ import annotations

from dataclasses import dataclass

__all__ = ["Place"]


@dataclass(frozen=True)
class Place:
    key: str
    name: str
    kind: str
    x: int
    y: int
    w: int
    h: int
    indoor: bool = True
    hours: tuple[int, int] | None = None  # open from, open until (24 = midnight); None = always
    capacity: int | None = None
    blurb: str = ""

    @property
    def door(self) -> tuple[int, int]:
        """The tile in front of the entrance, below the middle of the bottom wall."""
        return (self.x + self.w // 2, self.y + self.h)

    @property
    def centre(self) -> tuple[int, int]:
        return (self.x + self.w // 2, self.y + self.h // 2)
