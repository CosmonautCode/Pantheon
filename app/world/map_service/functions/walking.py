"""One walk between two places: what bars the way, the walk itself, and a walk that does not fit
in what is left of the hour. Such a walk starts now and ends next hour (plan 39, feature 2): the
villager sets off, arrives before the next hour's turns, and has the rest of that hour.

State: ``world_state["trips"]`` {slug: {from, to, minutes, late}} and
``world_state["trips_late"]`` {round, minutes: {slug: minutes of this hour spent walking}}.
"""

from __future__ import annotations

import json

from app.foundation.common_service import walks
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import bodies, events, world_state
from app.world.map_service.functions import boards, opening, paths, places, weather

__all__ = ["barred", "bring", "late", "on_round", "sky", "walk"]

HOUR = 60


def sky(round_no: int) -> str:
    return weather.weather_at(world_state.get_int("seed", 7), round_no)


def barred(me: Body, origin: str, key: str) -> str | None:
    """Why ``me`` cannot go from ``origin`` into ``key`` now, or ``None``."""
    target = places.PLACES[key]
    if boards.boarded(origin):  # doc 35
        return "The door is boarded up. Take the boards down first (unboard_home)."
    if boards.boarded(key):
        return f"{target.name} is boarded up from inside. Nobody can get in."
    if target.kind == "home" and key != me.home_place:
        owner = next((b for b in bodies.all_bodies() if b.home_place == key), None)
        if owner and owner.home_locked and owner.place != key:
            return f"{target.name} is locked and nobody is home."
    if target.capacity and len(bodies.at_place(key)) >= target.capacity:
        return f"{target.name} is full."
    return None


def _trips() -> dict[str, dict]:
    return json.loads(world_state.get("trips") or "{}")


def _set_off(run: TurnRun, origin: str, key: str, minutes: int) -> str:
    trips = _trips()
    trips[run.slug] = {"from": origin, "to": key, "minutes": minutes,
                       "late": minutes - run.minutes_left}  # fmt: skip
    world_state.set_value("trips", json.dumps(trips))
    run.minutes_left = 0
    return (f"You set off for {places.PLACES[key].name} ({minutes} minutes). You arrive early next "
            "hour. End your turn now.")  # fmt: skip


def _move(slug: str, origin: str, key: str, round_no: int) -> None:
    bodies.update(slug, place=key, place_since=round_no)
    bodies.add_stats(slug, energy=-paths.walk_energy(origin, key))


async def walk(run: TurnRun, key: str, *, carry: bool = True) -> str:
    """Walk to ``key`` in this turn. ``carry``: a walk too long for the hour sets off now and
    arrives next hour; without it, it is refused. Raises ``Refused`` when the way is barred."""
    me, origin = bodies.get(run.slug), run.place
    target, now = places.PLACES[key], sky(run.round)
    reason = barred(me, origin, key)
    if reason:
        raise Refused(reason)
    minutes = paths.walk_minutes(origin, key, storm=now == "storm")
    if carry and minutes > run.minutes_left and run.kind in REGULAR_ONLY:
        return _set_off(run, origin, key, minutes)
    await walks.cross(run.slug, origin, key)  # dynamic mode: wait for the place (plan 31)
    if target.capacity and len(bodies.at_place(key)) >= target.capacity:
        await walks.cross(run.slug, key, origin)  # it filled while this villager waited
        raise Refused(f"{target.name} is full.")
    run.spend(minutes)
    _move(run.slug, origin, key, run.round)
    run.place = key
    events.record(run, "moved", f"{me.first_name} arrived at {target.name}.",
                  data={"from": origin, "to": key, "minutes": minutes})  # fmt: skip
    note = opening.closed_reason(key, run.round, now, run.shut)
    run.place_open = note is None  # the place tools offered next follow the new place
    turned = [b.first_name for b in bodies.at_place(key) if b.status == "zombie"]
    if turned:  # doc 35
        return f"You reach {target.name}. ZOMBIE! {', '.join(turned)} is here. Get out now!"
    return f"You walk to {target.name} ({minutes} minutes)." + (f" {note}" if note else "")


def bring(slug: str, key: str, round_no: int) -> int | None:
    """``slug`` walks to ``key`` before the hour's turns: they are expected there (an occasion).
    Returns the minutes, or ``None`` when the way is barred or longer than an hour."""
    me = bodies.get(slug)
    if me is None or me.place not in places.PLACES or barred(me, me.place, key):
        return None
    origin, minutes = me.place, paths.walk_minutes(me.place, key, storm=sky(round_no) == "storm")
    if minutes > HOUR:
        return None
    _move(slug, origin, key, round_no)
    events.append(round_no, "moved", actor=slug, place=key,
                  text=f"{me.first_name} arrived at {places.PLACES[key].name}.",
                  data={"from": origin, "to": key, "minutes": minutes})  # fmt: skip
    return minutes


def on_round(round_no: int) -> list[str]:
    """Bring in everyone who set off last hour. A trip ends without arriving when the walker is no
    longer awake or has gone elsewhere, or when the way is barred. Returns who arrived."""
    arrived, kept, spent = [], {}, {}
    for slug, trip in _trips().items():
        me = bodies.get(slug)
        if me is None or me.status != "awake" or me.place != trip["from"]:
            continue
        if trip["to"] not in places.PLACES:
            continue
        if trip["late"] >= HOUR:  # a storm: another hour on the road
            kept[slug], spent[slug] = {**trip, "late": trip["late"] - HOUR}, HOUR
            continue
        target, reason = places.PLACES[trip["to"]], barred(me, trip["from"], trip["to"])
        spent[slug] = trip["late"]
        if reason:
            text = f"You turned back on the way to {target.name}: {reason}"
            events.append(round_no, "turned_back", actor=slug, target=slug, public=False, text=text)
            continue
        _move(slug, trip["from"], trip["to"], round_no)
        data = {name: trip[name] for name in ("from", "to", "minutes")}
        text = f"{me.first_name} arrived at {target.name}."
        events.append(round_no, "moved", actor=slug, place=trip["to"], text=text, data=data)
        arrived.append(slug)
    world_state.set_value("trips", json.dumps(kept))
    world_state.set_value("trips_late", json.dumps({"round": round_no, "minutes": spent}))
    return arrived


def late(slug: str, round_no: int) -> int:
    """Minutes of hour ``round_no`` that ``slug`` spent finishing last hour's walk."""
    found = json.loads(world_state.get("trips_late") or "{}")
    return found.get("minutes", {}).get(slug, 0) if found.get("round") == round_no else 0
