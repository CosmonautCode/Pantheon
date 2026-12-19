"""How long an experiment takes, from how fast this computer played before."""

from __future__ import annotations

import statistics

from app.config import Settings
from app.foundation.database_service.functions import peek

__all__ = ["pace"]

_LOOK, _ENOUGH = 3, 4  # the newest worlds looked at, and the measures one must have


def pace(settings: Settings) -> float | None:
    """Real minutes per village hour in the newest worlds, or ``None`` when nothing was played."""
    worlds = sorted(settings.SIMS_DIR.glob("*/world.db"), key=lambda p: p.stat().st_mtime,
                    reverse=True)[:_LOOK]  # fmt: skip
    for world in worlds:
        gaps = peek.hour_minutes(world)
        if len(gaps) >= _ENOUGH:
            return round(statistics.median(gaps), 1)
    return None
