"""The one local model the AI page marks Recommended for this computer (plan 30).

Only a model with a tool-call probe score (``probe_score``, of 28, from the plan 30 tests) can
be picked. Among those that fit and make a turn faster than ``SLOW_TURN_MINUTES``, the best
quality counts first: every model within ``QUALITY_MARGIN`` points of the best is "best
quality", and of these the fastest wins (then the smaller download).
"""

from __future__ import annotations

from typing import Any

from app.agent.local_model_service.functions import fit

__all__ = ["QUALITY_MARGIN", "best"]

QUALITY_MARGIN = 2  # probe points: a smaller gap is within the probe's run-to-run spread


def best(assessed: list[dict[str, Any]]) -> str | None:
    """``assessed``: catalog entries with their ``fit.assess`` result. The id, or None."""
    for room in (("fits",), ("fits", "tight")):
        ready = [m for m in assessed if m.get("probe_score") is not None and m["fit"] in room
                 and m["turn_minutes"] <= fit.SLOW_TURN_MINUTES]  # fmt: skip
        if ready:
            top = max(m["probe_score"] for m in ready)
            good = [m for m in ready if m["probe_score"] >= top - QUALITY_MARGIN]
            return min(good, key=lambda m: (m["turn_minutes"], m["size"]))["id"]
    return None
