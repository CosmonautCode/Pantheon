"""Breakdowns for the Insights bar charts: who talks to whom, who commits the crimes, and how
each recent vote went (turnout and the share voting yes)."""

from __future__ import annotations

from collections import Counter
from typing import Any

from app import defaults
from app.foundation.common_service import agents
from app.foundation.database_service.repositories import bodies, events, town

__all__ = ["breakdowns", "offenders", "talk_pairs", "votes"]

_TALK = frozenset({"said", "asked", "whispered", "told"})
_LOOKBACK = 5000  # events read; older talk and crime drop out of the charts
_TOP = 10


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def talk_pairs(recent: list[dict]) -> list[dict]:
    """The pairs of villagers who speak to each other most, either way round."""
    people = set(agents.slugs())
    pairs = Counter(
        tuple(sorted((e["actor"], e["target"])))
        for e in recent
        if e["kind"] in _TALK and e["actor"] in people and e["target"] in people
        and e["actor"] != e["target"]
    )  # fmt: skip
    return [{"label": f"{_first(a)} & {_first(b)}", "value": n}
            for (a, b), n in pairs.most_common(_TOP)]  # fmt: skip


def offenders(recent: list[dict]) -> list[dict]:
    """Crimes by villager."""
    people = set(agents.slugs())
    found = Counter(e["actor"] for e in recent
                    if e["kind"] in defaults.CRIMES and e["actor"] in people)  # fmt: skip
    return [{"label": _first(s), "value": n} for s, n in found.most_common(_TOP)]


def votes() -> list[dict]:
    """The latest decided or open proposals, oldest first: turnout and yes share (0 to 100)."""
    living = max(1, len(bodies.living()))
    found = []
    for p in reversed(town.proposals(limit=_TOP)):
        cast = Counter(town.votes_on(p["id"]).values())
        decided = cast["yes"] + cast["no"]
        found.append({
            "label": f"#{p['id']} {p['kind'].replace('_', ' ')}",
            "turnout": round(100 * sum(cast.values()) / living),
            "yes": round(100 * cast["yes"] / decided) if decided else None,
        })  # fmt: skip
    return found


def breakdowns() -> dict[str, Any]:
    recent = events.latest(_LOOKBACK)
    return {"talk_pairs": talk_pairs(recent), "offenders": offenders(recent), "votes": votes()}
