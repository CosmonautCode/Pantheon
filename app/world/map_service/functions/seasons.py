"""The year (plan 39, feature 10): four seasons of ``SEASON_DAYS`` days, ``FIRST_SEASON`` on day 1,
what each does to the land, and the snow that lies. With ``SEASON_DAYS`` 0 (older saves) there are
none.

State: ``world_state["snow"]``, how deep the snow lies, 0 to 100.
"""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import world_state

__all__ = ["NAMES", "WINTER", "describe", "days_to_winter", "first", "half_way", "index", "settle",
           "snow", "snowing", "yields"]  # fmt: skip

NAMES = ("spring", "summer", "autumn", "winter")
AUTUMN, WINTER = 2, 3
_FALLS, _TRODDEN, _MELTS = 8, 1, 6  # snow an hour: while it snows, in dry winter hours, after


def index(round_no: int) -> int | None:
    """0 spring to 3 winter, or ``None`` in a world without seasons."""
    days = int(defaults.SEASON_DAYS)
    if days <= 0:
        return None
    return ((village_time.day_of(round_no) - 1) // days + first()) % 4


def first() -> int:
    """The season of day 1, as ``index`` counts them."""
    return NAMES.index(defaults.FIRST_SEASON)


def _day_in(round_no: int) -> int:
    return (village_time.day_of(round_no) - 1) % int(defaults.SEASON_DAYS) + 1


def half_way(round_no: int) -> bool:
    """The middle day of a season."""
    return _day_in(round_no) == max(1, int(defaults.SEASON_DAYS) // 2)


def days_to_winter(round_no: int) -> int | None:
    """In autumn: the days left before winter. Otherwise ``None``."""
    if index(round_no) != AUTUMN:
        return None
    return int(defaults.SEASON_DAYS) - _day_in(round_no) + 1


def describe(round_no: int) -> str:
    """"Winter, day 3 of 8. Snow covers the ground", or nothing without seasons."""
    season = index(round_no)
    if season is None:
        return ""
    text = f"{NAMES[season].capitalize()}, day {_day_in(round_no)} of {defaults.SEASON_DAYS}"
    depth = snow()
    return text + (". Snow covers the ground" if depth >= 30 else "")


def yields(place: str, round_no: int) -> float:
    """What the season leaves of a shift's goods at ``place`` (1.0 is the usual)."""
    season, shares = index(round_no), defaults.SEASON_YIELD.get(place)
    return float(shares[season]) if season is not None and shares else 1.0


def snowing(weather: str, round_no: int) -> bool:
    return weather == "snow" or (weather == "storm" and index(round_no) == WINTER)


def snow() -> int:
    return world_state.get_int("snow", 0)


def settle(round_no: int, weather: str) -> None:
    """One hour of snow falling, trodden down or melting."""
    before = snow()
    if snowing(weather, round_no):
        change = _FALLS
    else:
        change = -_TRODDEN if index(round_no) == WINTER else -_MELTS
    depth = max(0, min(100, before + change))
    if depth != before:
        world_state.set_value("snow", depth)
