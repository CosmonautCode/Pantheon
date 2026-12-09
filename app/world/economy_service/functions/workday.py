"""The working day (plan 15): pay is for the share of an 8-shift day worked since the last
payday at 18:00, and a shift outside 08:00 to 17:00 counts 25% more (overtime)."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events

__all__ = [
    "FULL_DAY", "OVERTIME", "WORK_FROM", "WORK_TO", "day_share", "overtime", "shifts_today",
]  # fmt: skip

FULL_DAY = defaults.FULL_DAY
WORK_FROM, WORK_TO, OVERTIME = defaults.WORK_FROM, defaults.WORK_TO, defaults.OVERTIME


def _pay_window(round_no: int) -> int:
    """Shifts since the last payday (18:00): evening work is paid the next day."""
    return round_no - 24


def _shifts(slug: str, round_no: int, place: str | None) -> list[dict]:
    since = _pay_window(round_no)
    return [
        e for e in events.latest(1500, kind="worked")
        if e["actor"] == slug and since < e["round"] <= round_no
        and (place is None or e["place"] == place)
    ]  # fmt: skip


def shifts_today(slug: str, round_no: int, place: str | None = None) -> int:
    return len(_shifts(slug, round_no, place))


def overtime(hour: int) -> bool:
    return not WORK_FROM <= hour < WORK_TO


def day_share(slug: str, round_no: int, place: str | None = None) -> float:
    """The share of a full day's pay earned since the last payday: 1/8 a shift in normal
    hours, 25% more a shift outside them, at most 8 shifts counted."""
    worked = _shifts(slug, round_no, place)[:FULL_DAY]
    weights = [OVERTIME if overtime(village_time.hour_of(e["round"])) else 1.0 for e in worked]
    return sum(weights) / FULL_DAY
