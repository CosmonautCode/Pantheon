"""One scenario, as its file holds it: the world it starts from, what happens in it, how many days
its story lasts and which Overseer powers are held back until then. Win, lose and medals are from
when scenarios had goals: old and shared files may still hold them."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

__all__ = ["Condition", "Medals", "ScenarioData", "Step"]

Op = Literal[">=", "<=", ">", "<", "=="]


class Condition(BaseModel):
    """A measure of the village against a number, e.g. at least 6 living."""

    metric: str
    op: Op = ">="
    value: int
    groups: list[list[str]] = []  # the two sides, for the measures of a feud


class Step(BaseModel):
    """One Overseer action at a village day and hour."""

    title: str = Field(max_length=120)
    day: int = Field(1, ge=1, le=120)
    hour: int = Field(7, ge=0, le=23)
    action: str
    params: dict[str, Any] = {}
    repeat_hours: int | None = Field(None, ge=1, le=240)


class Medals(BaseModel):
    """A win is bronze. These two marks of one measure make it silver or gold."""

    metric: str = "living"
    op: Op = ">="
    silver: int
    gold: int
    groups: list[list[str]] = []


class ScenarioData(BaseModel):
    key: str = Field(pattern=r"^[a-z0-9-]{2,40}$")
    label: str = Field(min_length=1, max_length=40)
    tagline: str = Field("", max_length=120)
    story: str = Field("", max_length=1200)
    builtin: bool = False
    map: str = "lemnos"
    seed: int = Field(7, ge=0, le=2**31)
    government: str = ""  # a preset whose settings apply first
    values: dict[str, Any] = {}
    villagers: list[str] | None = None
    steps: list[Step] = []
    days: int = Field(7, ge=1, le=120)  # the last day
    end_hour: int = Field(21, ge=0, le=23)
    early: int | None = Field(None, ge=1)  # not used now
    win: list[Condition] = []  # not used now: a scenario has no goal (old files may hold one)
    lose: list[Condition] = []
    medals: Medals | None = None
    powers: list[str] | None = None  # allowed until it is over. ``None``: every power
