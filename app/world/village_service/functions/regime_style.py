"""The government type as the island shows it (its banner and the flag on the Government Hall).

The stored regime says only who decides (democracy, emergency rule, dictatorship). Communism is
its laws: every job is a state job. A ruler who governs by decree flies the ruler's own banner.
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import town, world_state

__all__ = ["style"]


def style() -> str:
    """dictatorship, communism, emergency rule or democracy."""
    nation = json.loads(world_state.get("nations") or "{}").get("halden", {})
    regime = nation.get("regime", "democracy")
    if regime != "dictatorship" and town.laws_of("state_jobs"):
        return "communism"
    return regime
