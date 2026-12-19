"""One experiment: the sides it compares, and how often and how long each is played."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field

__all__ = ["Arm", "LabSpec"]


class Arm(BaseModel):
    """One side of the comparison: what is different about its worlds."""

    label: str = Field(min_length=1, max_length=40)
    government: str = ""  # a preset
    values: dict[str, Any] = {}
    map: str = "lemnos"
    model: str = ""  # an NVIDIA model name; empty: the app's own


class LabSpec(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    arms: list[Arm] = Field(min_length=1, max_length=4)
    runs: int = Field(3, ge=1, le=10)  # of each side
    days: int = Field(3, ge=1, le=14)
    seed: int = Field(7, ge=0, le=2**30)
    villagers: list[str] | None = None
    benchmark: bool = False
