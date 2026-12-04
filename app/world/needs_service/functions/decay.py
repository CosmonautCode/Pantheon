"""Needs change every village hour (doc 04 table), then the effects apply.

``tick_all`` runs at the start of each round for every body. Each body keeps ``needs_round``,
so an hour is never counted twice.
"""

from __future__ import annotations

from app.foundation.common_service import village_time
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events
from app.world.needs_service.functions import collapse

__all__ = ["hour_deltas", "tick", "tick_all"]


def hour_deltas(body: Body, round_no: int) -> dict[str, int]:
    """What one hour does to a body (before collapse checks)."""
    night = village_time.is_night(round_no)
    asleep = body.status == "asleep"
    at_home = body.place == body.home_place
    deltas = {"fullness": -4, "social": 0 if asleep else -2}
    if asleep:
        deltas["energy"] = 12 if at_home else 6
        deltas["health"] = 3 if at_home else 1
    elif body.status == "unconscious":
        deltas["energy"] = 4
    else:
        deltas["energy"] = -5 if night else -3
    deltas["mood"] = 2 if body.mood < 50 else (-2 if body.mood > 50 else 0)
    harm = 0
    if body.fullness <= 0:
        harm -= 3
    if body.sick:
        harm -= 2
    if body.social < 20:
        deltas["mood"] -= 2
    deltas["health"] = deltas.get("health", 0) + harm
    return deltas


def _wake(body: Body, round_no: int) -> None:
    hour = village_time.hour_of(round_no)
    if body.status == "asleep" and (body.energy >= 100 or (hour >= 7 and body.energy >= 70)):
        bodies.update(body.slug, status="awake", status_until=None)
        events.append(round_no, "woke", actor=body.slug, place=body.place,
                      text=f"{body.name} woke up.")  # fmt: skip
    elif body.status in ("unconscious", "detained") and (body.status_until or 0) <= round_no:
        bodies.update(body.slug, status="awake", status_until=None)
        events.append(round_no, "woke" if body.status == "unconscious" else "released",
                      actor=body.slug, place=body.place,
                      text=f"{body.name} is up again.")  # fmt: skip


def tick(body: Body, round_no: int) -> Body:
    for hour in range(body.needs_round, round_no):
        if body.status == "faded":
            break
        body = bodies.add_stats(body.slug, **hour_deltas(body, hour))
        since = body.zero_energy_since
        if body.energy <= 0 and since is None:
            bodies.update(body.slug, zero_energy_since=hour)
        elif body.energy > 0 and since is not None:
            bodies.update(body.slug, zero_energy_since=None)
        if since is not None and hour - since >= collapse.ZERO_ENERGY_FADE:
            collapse.fade(body, hour, "48 hours without energy")
        elif body.health <= 0 and body.status != "unconscious":
            collapse.collapse(body, hour)
        elif body.energy <= 0 and body.status == "awake":
            collapse.faint(body, hour)
        body = bodies.get(body.slug) or body
    bodies.update(body.slug, needs_round=round_no)
    body = bodies.get(body.slug) or body
    _wake(body, round_no)
    return bodies.get(body.slug) or body


def tick_all(round_no: int) -> list[Body]:
    return [tick(body, round_no) for body in bodies.all_bodies() if body.status != "faded"]
