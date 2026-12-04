"""Night work while the village sleeps (doc 03): diaries and relationship reviews."""

from __future__ import annotations

import logging

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies
from app.mind.relationship_service import get_relationship_manager
from app.mind.social_service import get_social_manager

__all__ = ["NIGHT_HOUR", "night_due"]

logger = logging.getLogger(__name__)
NIGHT_HOUR = 2
_REVIEWS_PER_NIGHT = 3


async def night_due(round_no: int) -> int:
    """At 02:00: each living agent writes its diary and reviews a few relationships."""
    if village_time.hour_of(round_no) != NIGHT_HOUR or round_no < 20:
        return 0
    done = 0
    for body in bodies.all_bodies():
        if body.status == "faded":
            continue
        with agents.use(body.slug):
            await get_social_manager().nightly_diary(round_no)
            rel = get_relationship_manager()
            for other in rel.due_reviews()[:_REVIEWS_PER_NIGHT]:
                await rel.review(other, round_no)
        done += 1
    return done
