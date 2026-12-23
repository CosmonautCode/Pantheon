"""Night work while the village sleeps (doc 03): diaries and relationship reviews."""

from __future__ import annotations

import logging
from functools import partial

from app.foundation.common_service import agents, village_time
from app.foundation.database_service.repositories import bodies
from app.foundation.events_service import get_event_hub
from app.mind.relationship_service import get_relationship_manager
from app.mind.social_service import get_social_manager
from app.sim.ambition_service import get_ambition_manager

__all__ = ["NIGHT_HOUR", "night_due"]

logger = logging.getLogger(__name__)
NIGHT_HOUR = 2
_REVIEWS_PER_NIGHT = 3


def _read_wish(slug: str, round_no: int, text: str) -> str:
    return get_ambition_manager().take(slug, text, round_no)


async def night_due(round_no: int) -> int:
    """At 02:00: each living agent writes its diary and reviews a few relationships."""
    if village_time.hour_of(round_no) != NIGHT_HOUR or round_no < 20:
        return 0
    done, wants = 0, get_ambition_manager()
    writers = [b for b in bodies.all_bodies()  # the user writes no model diary
               if not b.is_dead and not agents.is_player(b.slug)]  # fmt: skip
    for body in writers:
        get_event_hub().publish(
            "system.status", state="night_work",
            text=f"Night work (02:00): {body.name}'s diary and relationship reviews "
            f"({done + 1} of {len(writers)}). Up to "
            f"{len(writers) * (1 + _REVIEWS_PER_NIGHT)} model calls; turns resume after.",
        )  # fmt: skip
        with agents.use(body.slug):
            await get_social_manager().nightly_diary(
                round_no, extra=wants.ask(body.slug, round_no),
                read=partial(_read_wish, body.slug, round_no),
            )  # fmt: skip
            wants.settle(body.slug, round_no)
            rel = get_relationship_manager()
            for other in rel.due_reviews()[:_REVIEWS_PER_NIGHT]:
                await rel.review(other, round_no)
        done += 1
    return done
