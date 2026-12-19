"""Achievements, in any world (plan 39): each is a rule over the log or over the village as it is.
They are looked at once an hour, and each is given once, for the player and not for the world."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable
from typing import NamedTuple

from app.foundation.app_settings_service import get_app_settings_manager
from app.foundation.common_service import village_time
from app.foundation.database_service.repositories import events
from app.foundation.events_service import get_event_hub
from app.sim.scenario_service.functions import metrics

__all__ = ["ALL", "check", "view"]


class _Achievement(NamedTuple):
    title: str
    about: str
    done: Callable[[Counter, int], bool]  # the events so far by kind, and the round


def _first(kind: str, count: int = 1) -> Callable[[Counter, int], bool]:
    return lambda counts, _round: counts[kind] >= count


def _days(days: int, *, nobody_died: bool = False) -> Callable[[Counter, int], bool]:
    def done(counts: Counter, round_no: int) -> bool:
        if village_time.day_of(round_no) <= days or metrics.value("living") < 5:
            return False
        return not nobody_died or not counts["died"] + counts["faded"]

    return done


def _innocent(counts: Counter, _round: int) -> bool:
    """A jury found someone guilty who was not."""
    return counts["verdict"] > 0 and any(
        e["data"].get("guilty") and e["data"].get("guilty_in_truth") is False
        for e in events.latest(200, kind="verdict")
    )


def _rich(_counts: Counter, _round: int) -> bool:
    return metrics.value("treasury") >= 5000


def _survived_outbreak(counts: Counter, _round: int) -> bool:
    return (counts["outbreak_started"] > 0 and not metrics.value("zombies")
            and counts["outbreak_cured"] + counts["zombie_down"] > 0
            and metrics.value("living") >= 5)  # fmt: skip


ALL: dict[str, _Achievement] = {
    "first_day": _Achievement("Good morning", "See day 2 with 5 or more alive", _days(1)),
    "week": _Achievement("A whole week", "Reach day 8 with 5 or more alive", _days(7)),
    "all_safe": _Achievement("Everyone home", "Reach day 8 and nobody has died",
                             _days(7, nobody_died=True)),  # fmt: skip
    "year": _Achievement("Four seasons", "Reach day 33 with 5 or more alive", _days(32)),
    "vote": _Achievement("The people have spoken", "An election ends", _first("election_result")),
    "coup": _Achievement("Long live the ruler", "A villager takes all power", _first("coup")),
    "strike": _Achievement("Tools down", "The villagers go on strike", _first("strike")),
    "trial": _Achievement("Order in court", "A jury gives its verdict", _first("verdict")),
    "innocent": _Achievement("The wrong one", "A jury condemns somebody innocent", _innocent),
    "secret": _Achievement("Out of the bag", "A secret becomes known to all",
                           _first("secret_out")),  # fmt: skip
    "ambition": _Achievement("What they always wanted", "A villager reaches an ambition",
                             _first("ambition_reached")),  # fmt: skip
    "builder": _Achievement("Laid the last stone", "The villagers finish a building",
                            _first("place_built")),  # fmt: skip
    "fire": _Achievement("Bucket chain", "A fire is put out", _first("fire_out")),
    "outbreak": _Achievement("Still human", "End an outbreak with 5 or more alive",
                             _survived_outbreak),  # fmt: skip
    "rich": _Achievement("Full coffers", "The Treasury holds €5,000", _rich),
    "press": _Achievement("Read all about it", "Villagers write 10 articles",
                          _first("article_written", 10)),  # fmt: skip
}


def check(round_no: int) -> list[str]:
    """Give what was earned in the last hour. Returns the keys."""
    app = get_app_settings_manager()
    have, counts = app.achieved(), Counter(events.count_by_kind())
    earned = []
    for key, found in ALL.items():
        if key not in have and found.done(counts, round_no):
            app.achieve(key, village_time.label(round_no))
            earned.append(key)
            get_event_hub().publish("achievement", title=found.title, about=found.about)
    return earned


def view() -> list[dict]:
    """Every achievement, and when the player earned it (``None``: not yet)."""
    have = get_app_settings_manager().achieved()
    return [{"key": key, "title": a.title, "about": a.about, "earned": have.get(key)}
            for key, a in ALL.items()]  # fmt: skip
