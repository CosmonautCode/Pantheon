"""Village time. One round is one village hour. Round 0 is day 1 at 06:00. A leaf module."""

from __future__ import annotations

__all__ = [
    "DAY_END",
    "DAY_START",
    "ROUNDS_PER_DAY",
    "START_HOUR",
    "day_of",
    "hour_of",
    "is_night",
    "label",
    "round_at",
]

ROUNDS_PER_DAY = 24
START_HOUR = 6
DAY_START, DAY_END = 6, 21  # 06:00 to 21:00 is day


def hour_of(round_no: int) -> int:
    return (START_HOUR + round_no) % ROUNDS_PER_DAY


def day_of(round_no: int) -> int:
    """The village day, counted from 1."""
    return (START_HOUR + round_no) // ROUNDS_PER_DAY + 1


def is_night(round_no: int) -> bool:
    hour = hour_of(round_no)
    return not DAY_START <= hour < DAY_END


def round_at(day: int, hour: int) -> int:
    """The round on ``day`` at ``hour`` (inverse of ``day_of`` and ``hour_of``)."""
    return (day - 1) * ROUNDS_PER_DAY + hour - START_HOUR


def label(round_no: int, minute: int = 0) -> str:
    return f"Day {day_of(round_no)}, {hour_of(round_no):02d}:{minute:02d}"
