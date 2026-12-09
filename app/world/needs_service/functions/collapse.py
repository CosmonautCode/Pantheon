"""Collapse, fainting and fading (doc 04, decision D4)."""

from __future__ import annotations

from app import defaults
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, items
from app.world.needs_service.functions import sick_leave

__all__ = [
    "COLLAPSE_ROUNDS",
    "FADE_COLLAPSES",
    "FADE_WINDOW",
    "ZERO_ENERGY_FADE",
    "collapse",
    "faint",
    "fade",
]

COLLAPSE_ROUNDS = defaults.COLLAPSE_ROUNDS
FADE_COLLAPSES, FADE_WINDOW = defaults.FADE_COLLAPSES, defaults.FADE_WINDOW
ZERO_ENERGY_FADE = defaults.ZERO_ENERGY_FADE


def fade(body: Body, round_no: int, why: str) -> None:
    bodies.update(body.slug, status="faded", status_until=None)
    events.append(round_no, "faded", actor=body.slug, place=body.place, data={"why": why},
                  text=f"{body.name} faded from the village ({why}).")  # fmt: skip


def collapse(body: Body, round_no: int) -> None:
    """Health 0: carried to the Clinic, unconscious 12 hours, wakes with health 30."""
    sick_leave.start(body.slug, round_no)
    recent = [r for r in body.collapses if round_no - r < FADE_WINDOW] + [round_no]
    for item in items.held(body.slug):
        items.move(item["id"], None, "ground", body.place)
    bodies.update(
        body.slug, status="unconscious", status_until=round_no + COLLAPSE_ROUNDS,
        health=30, collapses=recent, place="clinic",
    )  # fmt: skip
    events.append(round_no, "collapsed", actor=body.slug, place=body.place,
                  data={"from": body.place, "to": "clinic", "count": len(recent)},
                  text=f"{body.name} collapsed and was carried to the Clinic.")  # fmt: skip
    if len(recent) >= FADE_COLLAPSES:
        fade(body, round_no, f"{len(recent)} collapses in a week")


def faint(body: Body, round_no: int) -> None:
    """Energy 0 while awake: unconscious (no end round) until energy reaches the wake level
    in ``needs_rules``, health -10. A collapse keeps its fixed ``status_until``."""
    bodies.update(body.slug, status="unconscious", status_until=None)
    bodies.add_stats(body.slug, health=-10)
    sick_leave.start(body.slug, round_no)
    events.append(round_no, "fainted", actor=body.slug, place=body.place,
                  text=f"{body.name} fainted from exhaustion.")  # fmt: skip
