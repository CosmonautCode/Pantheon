"""Death and fainting (doc 04, decision D4; doc 24).

Health 0 is death, and death is final: the body lies where the villager fell until someone
carries it to the Graveyard and buries it (``item_service/functions/burial.py``). Energy 0 while
awake is a faint, not death.
"""

from __future__ import annotations

from app.foundation.database_service.models import DEAD, Body
from app.foundation.database_service.repositories import bodies, events, items
from app.world.needs_service.functions import sick_leave

__all__ = ["die", "die_if_spent", "faint"]


def die(body: Body, round_no: int, why: str) -> None:
    """The villager dies where they are. What they held falls to the ground there."""
    for item in items.held(body.slug):
        items.move(item["id"], None, "ground", body.place)
    bodies.update(body.slug, status=DEAD, status_until=None, health=0, buried_round=None,
                  zero_energy_since=None)  # fmt: skip
    events.append(round_no, "died", actor=body.slug, place=body.place,
                  data={"why": why, "reach": "village"},
                  text=f"{body.name} has died ({why}).")  # fmt: skip


def die_if_spent(slug: str, round_no: int, why: str) -> bool:
    """Death at once when a blow takes health to 0, not at the next hour. True if they died."""
    body = bodies.get(slug)
    if body is None or body.is_dead or body.health > 0:
        return False
    die(body, round_no, why)
    return True


def faint(body: Body, round_no: int) -> None:
    """Energy 0 while awake: unconscious (no end round) until energy reaches the wake level
    in ``needs_rules``, health -10. If that takes health to 0, the next check is death."""
    bodies.update(body.slug, status="unconscious", status_until=None)
    bodies.add_stats(body.slug, health=-10)
    sick_leave.start(body.slug, round_no)
    events.append(round_no, "fainted", actor=body.slug, place=body.place,
                  text=f"{body.name} fainted from exhaustion.")  # fmt: skip
