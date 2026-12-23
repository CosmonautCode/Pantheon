"""Checks every A2A tool shares: who the target is, whether they are in reach, caps."""

from __future__ import annotations

import json

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, relationships, world_state
from app.world.map_service import get_map_manager

__all__ = [
    "AIMED_LIMIT", "FIGURE_NAMES", "aim", "here", "is_figure", "overseer_here", "reach",
    "target", "within_hearing",
]  # fmt: skip

AIMED_LIMIT = 4  # actions aimed at one agent per turn (doc 05 guards)
# What villagers may call the Overseer's figure. "overseer" stays for turns from older saves.
FIGURE_NAMES = frozenset({"figure", "shimmering figure", "figure in shimmering light", "overseer"})
_GODS = frozenset({"themis", "goddess", "the goddess"})


def is_figure(name: str) -> bool:
    return name.strip().lower().removeprefix("the ") in FIGURE_NAMES


def target(run: TurnRun, name: str) -> Body:
    """The villager called ``name``. Refuses unknown names, oneself and the dead."""
    if name.strip().lower() in _GODS:
        raise Refused("Themis is not here. People pray at her statue on the cape.")
    if is_figure(name):
        raise Refused(
            "To speak to the shimmering figure, use say_to with villager 'the figure', "
            "only where it stands."
        )
    slug = agents.slug_for(name)
    if slug is None:
        raise Refused(f"There is nobody called {name} in the village.")
    if slug == run.slug:
        raise Refused("That is you.")
    body = bodies.get(slug)
    if body is None or body.is_dead:
        raise Refused(f"{agents.name_of(slug)} has died.")
    return body


def within_hearing(run: TurnRun, body: Body) -> bool:
    return body.place in get_map_manager().hearing_places(run.place)


def here(run: TurnRun, name: str, *, awake: bool = True) -> Body:
    """A villager at the same place (or in earshot outdoors)."""
    body = target(run, name)
    if not within_hearing(run, body):
        raise Refused(f"{body.first_name} is not here. Use where_is or go to them.")
    if awake and body.status != "awake":
        raise Refused(f"{body.first_name} is {body.status}.")
    return body


def _last_seen(body: Body) -> str | None:
    return (relationships.get(body.slug) or {}).get("last_seen_place")


async def reach(run: TurnRun, name: str) -> Body:
    """A villager to talk to: someone here, or someone awake where the acting villager last saw
    them, who is walked to first when the hour has room (plan 39, feature 2). Nobody is found by
    magic: someone who has moved on since is not here."""
    body = target(run, name)
    if within_hearing(run, body):
        return here(run, name)
    maps, seen = get_map_manager(), _last_seen(body)
    place = maps.place(seen) if seen else None
    if body.status == "awake" and place and seen == body.place and run.kind in REGULAR_ONLY:
        try:
            run.walked = await maps.walk(run, seen, carry=False)
        except Refused as err:
            raise Refused(f"{body.first_name} is not here but at {place.name}. {err}") from err
        return here(run, name)
    hint = " Ask who has seen them."
    if place and seen != run.place:
        hint = f" You last saw them at {place.name}."
    raise Refused(f"{body.first_name} is not here.{hint}")


def aim(run: TurnRun, body: Body) -> None:
    if run.aimed[body.slug] >= AIMED_LIMIT:
        raise Refused(f"You have done enough to {body.first_name} this hour. Let them answer.")
    run.aimed[body.slug] += 1


def overseer_here(run: TurnRun) -> bool:
    found = json.loads(world_state.get("overseer_at") or "null")
    return bool(found) and found["place"] == run.place
