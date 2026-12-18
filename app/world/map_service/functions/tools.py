"""Moving and looking tools (core): go_to, look_around, where_is, list_places."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, walks
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, relationships, world_state
from app.world.map_service.functions import boards, opening, paths, places, weather

__all__ = ["TOOLS", "go_to", "list_places", "look_around", "where_is"]


def _weather(round_no: int) -> str:
    return weather.weather_at(world_state.get_int("seed", 7), round_no)


async def go_to(ctx: RunContext[TurnRun], place: str) -> str:
    """Walk to another place in the village. Walking takes village time and a little energy.

    Args:
        place: Where to go, e.g. "the cafe", "home", "house 3", "the market".
    """
    run = ctx.deps
    me = bodies.get(run.slug)
    key = places.resolve(place, me.home if me else None)
    if key is None or me is None:
        raise Refused(f"There is no place called {place}. Use list_places to see them.")
    if key == run.place:
        raise Refused("You are already here.")
    target = places.PLACES[key]
    if boards.boarded(run.place):  # doc 35
        raise Refused("The door is boarded up. Take the boards down first (unboard_home).")
    if boards.boarded(key):
        raise Refused(f"{target.name} is boarded up from inside. Nobody can get in.")
    if target.kind == "home" and key != me.home_place:
        owner = next((b for b in bodies.all_bodies() if b.home_place == key), None)
        if owner and owner.home_locked and owner.place != key:
            raise Refused(f"{target.name} is locked and nobody is home.")
    if target.capacity and len(bodies.at_place(key)) >= target.capacity:
        raise Refused(f"{target.name} is full.")
    origin = run.place
    await walks.cross(run.slug, origin, key)  # dynamic mode: wait for the place (plan 31)
    if target.capacity and len(bodies.at_place(key)) >= target.capacity:
        await walks.cross(run.slug, key, origin)  # it filled while this villager waited
        raise Refused(f"{target.name} is full.")
    sky = _weather(run.round)
    minutes = paths.walk_minutes(origin, key, storm=sky == "storm")
    run.spend(minutes)
    bodies.update(run.slug, place=key, place_since=run.round)
    bodies.add_stats(run.slug, energy=-paths.walk_energy(origin, key))
    run.place = key
    events.record(run, "moved", f"{me.first_name} arrived at {target.name}.",
                  data={"from": origin, "to": key, "minutes": minutes})  # fmt: skip
    note = opening.closed_reason(key, run.round, sky, run.shut)
    run.place_open = note is None  # the place tools offered next follow the new place
    turned = [b.first_name for b in bodies.at_place(key) if b.status == "zombie"]
    if turned:  # doc 35
        return f"You reach {target.name}. ZOMBIE! {', '.join(turned)} is here. Get out now!"
    return f"You walk to {target.name} ({minutes} minutes)." + (f" {note}" if note else "")


async def look_around(ctx: RunContext[TurnRun]) -> str:
    """See who is here and what this place offers."""
    run = ctx.deps
    here = places.PLACES[run.place]
    others = [b for b in bodies.at_place(run.place) if b.slug != run.slug]
    lines = [f"You are at {here.name}: {here.blurb}."]
    note = opening.closed_reason(run.place, run.round, _weather(run.round))
    if note:
        lines.append(note)
    for body in others:
        state = "" if body.status == "awake" else f" ({body.status})"
        doing = f", {body.intention}" if body.intention and body.status == "awake" else ""
        lines.append(f"- {body.name}{state}{doing}")
    if not others:
        lines.append("Nobody else is here.")
    return "\n".join(lines)


async def where_is(ctx: RunContext[TurnRun], villager: str) -> str:
    """Where you last saw a villager.

    Args:
        villager: Their name.
    """
    slug = agents.slug_for(villager)
    if slug is None:
        raise Refused(f"There is nobody called {villager}.")
    row = relationships.get(slug)
    if not row or not row.get("last_seen_place"):
        return f"You have not seen {agents.name_of(slug)} yet."
    place = places.PLACES.get(row["last_seen_place"])
    return f"You last saw {agents.name_of(slug)} at {place.name if place else '?'}."


async def list_places(ctx: RunContext[TurnRun]) -> str:
    """List the places of the village, whether they are open, and the walk from here."""
    run = ctx.deps
    sky = _weather(run.round)
    me = bodies.get(run.slug)
    lines = []
    for place in places.PLACES.values():
        if place.kind == "home" and me and place.key != me.home_place:
            continue
        name = "your home" if place.kind == "home" else place.name
        note = opening.closed_reason(place.key, run.round, sky)
        walk = paths.walk_minutes(run.place, place.key, storm=sky == "storm")
        lines.append(f"- {name}: {'closed' if note else 'open'}, {walk} min walk")
    lines.append("- other houses: house 1 to house 10")
    return "\n".join(lines)


TOOLS = (
    ToolDef(go_to, minutes=0, kinds=frozenset({"regular", "boost", "reaction"})),
    ToolDef(look_around, minutes=0, kinds=ANY_TURN),
    ToolDef(where_is, minutes=0),
    ToolDef(list_places, minutes=0),
)
