"""Places closed for a while by a world event (a shortage), kept in ``world_state``."""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import world_state

__all__ = ["close_for", "closed_now"]


def _load() -> dict[str, int]:
    return json.loads(world_state.get("closures") or "{}")


def close_for(place: str, until_round: int) -> None:
    found = _load()
    found[place] = max(until_round, found.get(place, 0))
    world_state.set_value("closures", json.dumps(found))


def closed_now(round_no: int) -> set[str]:
    return {place for place, until in _load().items() if until > round_no}
