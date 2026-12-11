"""What the You tab shows (plan 27): your body, what you perceive, your turn and its tools.

The text is the same text a model reads on its turn, so the user and the villagers see the
island the same way.
"""

from __future__ import annotations

from typing import Any

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import TurnRun
from app.foundation.database_service.models import AWAY
from app.foundation.database_service.repositories import bodies, items, observations
from app.sim.turn_service.functions import player, view
from app.world.village_service import get_village_manager

__all__ = ["hud"]

_NEWS = 15


def hud(slug: str = agents.PLAYER) -> dict[str, Any]:
    body = bodies.get(slug)
    if body is None:
        return {"joined": False}
    with agents.use(slug):
        news = view.recently(observations.recent(limit=_NEWS))
        where = ""
        if body.status not in (AWAY, "dead"):
            round_no = get_village_manager().current_round()
            run = TurnRun(slug=slug, round=round_no, turn_id=0, kind="regular", calls_left=0,
                          minutes_left=0, place=body.place)  # fmt: skip
            where = view.where_text(run)
    return {
        "joined": True,
        "body": body.model_dump(),
        "where": where,
        "news": news,
        "items": sorted({item["kind"] for item in items.held(slug)}),
        "turn": player.active(),
        "tools": player.offered(),
    }
