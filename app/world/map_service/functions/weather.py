"""Weather from the world seed: it changes every 4 village hours and is the same on replay."""

from __future__ import annotations

from app.foundation.common_service import seeded

__all__ = ["BLOCK", "KINDS", "describe", "weather_at"]

BLOCK = 4
KINDS = ("clear", "cloudy", "rain", "storm", "heatwave")
_WEIGHTS = (40, 30, 20, 5, 5)
_WORDS = {
    "clear": "clear skies",
    "cloudy": "grey clouds",
    "rain": "steady rain",
    "storm": "a storm (walking takes twice as long)",
    "heatwave": "a heatwave (thirsty work)",
}


def weather_at(seed: int, round_no: int) -> str:
    block = max(0, round_no) // BLOCK
    return seeded.rng(seed, block, "weather").choices(KINDS, weights=_WEIGHTS)[0]


def describe(kind: str) -> str:
    return _WORDS.get(kind, kind)
