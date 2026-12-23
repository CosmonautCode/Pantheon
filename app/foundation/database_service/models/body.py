"""An agent's body as the world knows it (a row of ``bodies``)."""

from __future__ import annotations

import json

from pydantic import BaseModel, field_validator

from app import defaults

__all__ = ["AWAY", "DEAD", "REMOVED", "STATS", "Body"]

STATS = ("health", "energy", "fullness", "mood", "social", "warmth")
DEAD = "dead"  # final (doc 24): nothing brings a villager back
AWAY = "away"  # the user's villager left for now (plan 27): no turns, no needs, unseen
REMOVED = "removed"  # the place of someone the Overseer took out: no list shows them


class Body(BaseModel):
    slug: str
    name: str
    role: str
    home: int
    place: str
    status: str = "awake"  # awake, asleep, unconscious, detained, dead, away
    status_until: int | None = None
    health: int = defaults.BODY["health"]
    energy: int = defaults.BODY["energy"]
    fullness: int = defaults.BODY["fullness"]
    mood: int = defaults.BODY["mood"]
    social: int = defaults.BODY["social"]
    warmth: int = 100  # falls only in winter (plan 39)
    credits: int = defaults.BODY["credits"]
    skills: dict[str, int] = {}
    collapses: list[int] = []
    zero_energy_since: int | None = None
    sick: bool = False
    home_locked: bool = False
    needs_round: int = 0
    mood_word: str | None = None
    intention: str | None = None
    place_since: int | None = None  # the round they arrived where they are
    buried_round: int | None = None  # set when the dead are buried at the Graveyard

    @field_validator("skills", "collapses", mode="before")
    @classmethod
    def _parse_json(cls, value: object) -> object:
        return json.loads(value) if isinstance(value, str) else value

    @property
    def is_dead(self) -> bool:
        return self.status == DEAD

    @property
    def is_buried(self) -> bool:
        return self.is_dead and self.buried_round is not None

    @property
    def first_name(self) -> str:
        return self.name.split()[0]

    @property
    def home_place(self) -> str:
        """House 0 is no home (doc 34): the villager sleeps rough at the Harbour."""
        return f"home_{self.home}" if self.home else "port"

    def skill(self, name: str) -> int:
        return int(self.skills.get(name, 0))
