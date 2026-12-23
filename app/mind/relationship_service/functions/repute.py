"""Reputation (plan 39, feature 4): what someone is known for, in four parts. Each villager has
their own view, from the stories about the other that they saw or were told: what they saw counts
in full, what they heard counts by how much they believed it, and all of it fades in 20 days. The
village's view is the average. Standing (``standing.py``) is something else and does not change.
"""

from __future__ import annotations

import statistics

from app.foundation.database_service.repositories import bodies, rumours, world_state

__all__ = ["FADE", "TRAITS", "tilt", "view", "village", "words"]

TRAITS = {  # trait: (the word when it is high, the word when it is low)
    "honest": ("honest", "dishonest"),
    "generous": ("generous", "mean"),
    "peaceful": ("gentle", "violent"),
    "capable": ("good at what they do", "careless"),
}
FADE = 480  # hours until a story no longer counts
NOTABLE = 12  # this far from 50, people have a word for it
MOST = 0.15  # the most a reputation moves a price


def _score(stories: list[dict], now: int) -> dict[str, int]:
    found = dict.fromkeys(TRAITS, 50.0)
    for story in stories:
        if story["trait"] in found:
            fresh = max(0.0, 1 - (now - story["since_round"]) / FADE)
            found[story["trait"]] += story["sign"] * story["weight"] * story["belief"] * fresh
    return {trait: round(max(0, min(100, value))) for trait, value in found.items()}


def _now() -> int:
    return world_state.get_int("round", 0)


def view(viewer: str, about: str) -> dict[str, int]:
    """What ``viewer`` thinks ``about`` is like, each part from 0 to 100 (50: nothing known)."""
    now = _now()
    stories = [s for s in rumours.known_by(viewer, since=now - FADE) if s["about"] == about]
    return _score(stories, now)


def village() -> dict[str, dict[str, int]]:
    """Every living villager's reputation: the average of how the others see them."""
    now, living = _now(), [b.slug for b in bodies.living()]
    known = {slug: rumours.known_by(slug, since=now - FADE) for slug in living}
    found = {}
    for about in living:
        views = [_score([s for s in known[viewer] if s["about"] == about], now)
                 for viewer in living if viewer != about]  # fmt: skip
        found[about] = {t: round(statistics.mean(v[t] for v in views)) if views else 50
                        for t in TRAITS}  # fmt: skip
    return found


def words(viewer: str, about: str) -> str:
    """What stands out, in words: "dishonest, generous", or an empty text."""
    found = view(viewer, about)
    return ", ".join(TRAITS[t][0 if n > 50 else 1] for t, n in found.items()
                     if abs(n - 50) >= NOTABLE)  # fmt: skip


def tilt(viewer: str, about: str) -> float:
    """How much ``viewer`` leans to or against ``about`` in a deal, from -0.15 to 0.15: by whether
    they seem honest and generous."""
    found = view(viewer, about)
    lean = (found["honest"] + found["generous"] - 100) / 100
    return max(-MOST, min(MOST, lean * MOST))
