"""Night nudges: the bedtime to-do line, and who is too tired to be pulled into talk."""

from __future__ import annotations

from app import defaults
from app.foundation.common_service import village_time
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies
from app.world.needs_service.functions import needs_rules

__all__ = ["BEDTIME_LINE", "WORN_OUT_LINE", "todo", "too_tired_to_talk"]

BEDTIME_LINE = "Bedtime: go home and sleep. You lose 5 energy an hour awake at night."
WORN_OUT_LINE = ("Worn out (energy {energy}): go home and sleep now. At 0 energy you faint "
                 "where you stand and lie there hungry.")  # fmt: skip


def todo(slug: str, round_no: int) -> list[str]:
    body = bodies.get(slug)
    if body is None or body.status != "awake":
        return []
    if needs_rules.is_bedtime(round_no):
        return [BEDTIME_LINE]
    if body.energy < defaults.LOW_ENERGY:  # sleep early rather than faint before 22:00
        return [WORN_OUT_LINE.format(energy=body.energy)]
    return []


def too_tired_to_talk(body: Body, round_no: int) -> bool:
    """At night, a villager below 20 energy is left alone (decision D1: blocked)."""
    return village_time.is_night(round_no) and body.energy < defaults.NIGHT_TALK_ENERGY
