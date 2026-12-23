"""Weather as moving fronts (decision C): a seeded Markov chain over 3-hour blocks, with
seasons. The same seed gives the same weather, so replays and honest forecasts both work.
The Overseer can override it for some hours (``world_state.weather_override``).
"""

from __future__ import annotations

import json
import math
from functools import lru_cache

from app import defaults
from app.foundation.common_service import seeded
from app.foundation.database_service.errors import DatabaseNotConfigured
from app.foundation.database_service.repositories import world_state
from app.world.map_service.functions import seasons

__all__ = [
    "BLOCK", "KINDS", "describe", "forecast", "natural", "override", "set_override", "weather_at",
]  # fmt: skip

BLOCK = 3
KINDS = ("clear", "cloudy", "fog", "rain", "storm", "heatwave", "snow")
# Where each kind tends to go next (weights). Storms are short; clear spells last.
_NEXT = {
    "clear": {"clear": 62, "cloudy": 28, "fog": 4, "heatwave": 6},
    "cloudy": {"clear": 30, "cloudy": 40, "rain": 22, "fog": 6, "storm": 2},
    "fog": {"fog": 35, "cloudy": 40, "clear": 25},
    "rain": {"rain": 45, "cloudy": 35, "storm": 12, "clear": 8},
    "storm": {"rain": 55, "storm": 25, "cloudy": 20},
    "heatwave": {"heatwave": 55, "clear": 40, "cloudy": 5},
    "snow": {"snow": 60, "cloudy": 25, "clear": 15},  # only for forecasts: rain, in winter
}
_WORDS = {
    "clear": "clear skies",
    "cloudy": "grey clouds",
    "fog": "thick sea fog",
    "rain": "steady rain",
    "storm": "a storm (walking takes twice as long; the boat stays away)",
    "heatwave": "a heatwave (thirsty, tiring work)",
    "snow": "falling snow",
}


def _summer(block: int, season_days: int, first: int) -> float:
    """-1 (winter) to 1 (summer). A world without seasons has a 40-day year; with them, the peaks
    are in the middle of summer and of winter."""
    if not season_days:
        return math.sin(2 * math.pi * (block * BLOCK) / (40 * 24))
    day = block * BLOCK / 24 + first * season_days
    return math.sin(2 * math.pi * (day - season_days / 2) / (4 * season_days))


@lru_cache(maxsize=8)
def _chain(seed: int, blocks: int, season_days: int, first: int) -> tuple[str, ...]:
    state, found = "clear", []
    for block in range(blocks):
        weights = dict(_NEXT[state])
        summer = _summer(block, season_days, first)
        if "heatwave" in weights:
            weights["heatwave"] = max(0, weights["heatwave"] * (1 + 2 * summer))
        for wet in ("rain", "storm"):
            if wet in weights:
                weights[wet] = max(0, weights[wet] * (1 - 0.5 * summer))
        kinds, values = zip(*weights.items(), strict=True)
        state = seeded.rng(seed, block, "front").choices(kinds, weights=values)[0]
        start, end = block * BLOCK, block * BLOCK + BLOCK - 1
        winter = seasons.index(start) == seasons.WINTER
        # every winter comes in with snow: any block that touches its first day
        starts = any(seasons.index(r) == seasons.WINTER and seasons.first_day(r)
                     for r in (start, end))  # fmt: skip
        found.append("snow" if starts or (winter and state == "rain") else state)
    return tuple(found)


def natural(seed: int, round_no: int) -> str:
    block = max(0, round_no) // BLOCK
    size = (block // 256 + 1) * 256  # grow in steps so the cache is reused
    return _chain(seed, size, int(defaults.SEASON_DAYS), seasons.first())[block]


def override() -> dict | None:
    """The Overseer's weather, if any. With no world open there is none."""
    try:
        return json.loads(world_state.get("weather_override") or "null")
    except DatabaseNotConfigured:
        return None


def set_override(kind: str, start: int, hours: int) -> None:
    if kind not in KINDS:
        raise ValueError(f"weather must be one of {', '.join(KINDS)}")
    until = start + max(1, hours)
    world_state.set_value("weather_override", json.dumps({"kind": kind, "from": start,
                                                          "until": until}))  # fmt: skip


def weather_at(seed: int, round_no: int) -> str:
    forced = override()
    if forced and forced["from"] <= round_no < forced["until"]:
        return forced["kind"]
    return natural(seed, round_no)


def forecast(seed: int, round_no: int, days: int = 3) -> list[tuple[int, str]]:
    """The main weather of each of the next days (around noon), right about 80% of the time."""
    found = []
    for d in range(1, days + 1):
        noon = round_no + d * 24
        truth = natural(seed, noon)
        rng = seeded.rng(seed, noon, "forecast")
        if rng.random() < 0.2:
            truth = rng.choice(list(_NEXT[truth]))
        found.append((d, truth))
    return found


def describe(kind: str) -> str:
    return _WORDS.get(kind, kind)
