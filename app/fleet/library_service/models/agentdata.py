"""An agent as plain data (plan 18): what the agent editor edits and a library file holds.

``home`` is a house number; 0 means "any house", and the simulation picks one with room.
Which skills exist is checked by the library's functions (the work domain knows them).
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

__all__ = ["AgentData"]


class AmbitionData(BaseModel):
    """What the agent wants from life (plan 39). Whether it fits a world is checked there."""

    kind: str = Field(pattern=r"^[a-z]{2,20}$")
    target: str = Field("", max_length=60)
    amount: int = Field(0, ge=0, le=100000)
    why: str = Field("", max_length=160)


class AgentData(BaseModel):
    slug: str = Field(pattern=r"^[a-z][a-z0-9_]{1,31}$")
    name: str = Field(min_length=1, max_length=40)
    role: str = Field("", max_length=80)
    colour: str = Field("#8fbf8f", pattern=r"^#[0-9a-fA-F]{6}$")
    temperament: str = Field("", max_length=120)
    skills: dict[str, int] = {}
    persona: str = Field(min_length=20, max_length=2000)
    model: str | None = Field(None, max_length=120)
    home: int = Field(0, ge=0, le=80)
    workplace: str = Field("", pattern=r"^([a-z][a-z0-9_]{1,40})?$")  # plan 37: a place key
    ambition: AmbitionData | None = None  # None: they choose for themselves
    based_on: str | None = None
    builtin: bool = False

    @field_validator("skills")
    @classmethod
    def _levels(cls, skills: dict[str, int]) -> dict[str, int]:
        if any(not 1 <= level <= 3 for level in skills.values()):
            raise ValueError("a skill's level is 1, 2 or 3")
        return skills
