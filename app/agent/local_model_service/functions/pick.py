"""The local models the AI page marks for this computer (plan 30): Recommended and Fastest.

Recommended: the best play for its speed. Only a model with a ``play_score`` (from the plan 30
in-game tests: 100 - wasted calls % - repeated speech %) counts. Of those that fit and make a
turn in ``QUALITY_TURN_MINUTES`` or less, the highest play score wins (then the faster one).
With none, the older rule applies: the fastest model within ``QUALITY_MARGIN`` probe points
of the best ``probe_score``.

Fastest: of the models with a play score of at least ``MIN_PLAY_SCORE`` that fit, the one with
the shortest turn. The page shows it only when it is not the Recommended model.
"""

from __future__ import annotations

from typing import Any

from app.agent.local_model_service.functions import fit

__all__ = ["MIN_PLAY_SCORE", "QUALITY_MARGIN", "QUALITY_TURN_MINUTES", "best", "fastest"]

QUALITY_MARGIN = 2  # probe points: a smaller gap is within the probe's run-to-run spread
QUALITY_TURN_MINUTES = 1.0  # slower than this, the best player is too slow to recommend
MIN_PLAY_SCORE = 20  # below this a model plays badly (Qwen3.5-2B: 3), however fast it is


def _ready(assessed: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    """Models with ``key`` that fit well, else that fit tightly; all faster than the slow mark."""
    for room in (("fits",), ("fits", "tight")):
        ready = [m for m in assessed if m.get(key) is not None and m["fit"] in room
                 and m["turn_minutes"] <= fit.SLOW_TURN_MINUTES]  # fmt: skip
        if ready:
            return ready
    return []


def best(assessed: list[dict[str, Any]]) -> str | None:
    """``assessed``: catalog entries with their ``fit.assess`` result. The id, or None."""
    quick = [m for m in _ready(assessed, "play_score")
             if m["turn_minutes"] <= QUALITY_TURN_MINUTES]  # fmt: skip
    if quick:
        return max(quick, key=lambda m: (m["play_score"], -m["turn_minutes"]))["id"]
    ready = _ready(assessed, "probe_score")
    if not ready:
        return None
    top = max(m["probe_score"] for m in ready)
    good = [m for m in ready if m["probe_score"] >= top - QUALITY_MARGIN]
    return min(good, key=lambda m: (m["turn_minutes"], m["size"]))["id"]


def fastest(assessed: list[dict[str, Any]]) -> str | None:
    """The quickest model that still plays well enough. The id, or None."""
    ready = [m for m in _ready(assessed, "play_score") if m["play_score"] >= MIN_PLAY_SCORE]
    return min(ready, key=lambda m: (m["turn_minutes"], m["size"]))["id"] if ready else None
