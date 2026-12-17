"""The Mainland's helicopters on the island (doc 35 section 2c). A helicopter waits where it
landed until its work is done: its crew of four gets out, walks to the job, works, walks back,
boards, and only then does it fly off.

This runs in real time, a ``tick`` every ``TICK`` seconds (the turn engine's ``missions.py``), not
once an hour, so a fire is fought while you watch. ``hold`` counts the ticks a step takes: the
landing, a walk along the paths, a round of work.

A crew goes home when nothing is left to do, when its time is up, or when it is dismissed (the
governor's ``dismiss_aid``, the Overseer's recall). Soldiers have no end of their own.

State: ``world_state["flights"]`` [{id, kind, role, place, until, phase, hold}], with phase
``landing``, ``working`` or ``boarding``.
"""

from __future__ import annotations

import json
import math

from app.foundation.database_service.repositories import events, world_state
from app.world.disaster_service.functions import troops, visitors
from app.world.map_service import get_map_manager

__all__ = ["CREW", "TICK", "all_", "dismiss", "land", "tick"]

CREW, TICK = 4, 2.0
LANDING, WORK_TICKS = 5, 2  # ticks for the flight in (about 9 s), and for a step of work
_WALK, _LONGEST = 3.2, 10  # tiles a second (the viewer's walkers), most ticks a walk may take


def all_() -> list[dict]:
    return json.loads(world_state.get("flights") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("flights", json.dumps(found))


def land(kind: str, role: str, place: str, until: int, round_no: int) -> int:
    """A helicopter lands at ``place`` with its crew of four (or the food crate)."""
    number = world_state.get_int("flight_number", 0) + 1
    world_state.set_value("flight_number", number)
    _save([*all_(), {"id": number, "kind": kind, "role": role, "place": place, "until": until,
                     "phase": "landing", "hold": LANDING}])  # fmt: skip
    if role == "crate":
        visitors.drop_crate(place)
    else:
        visitors.arrive(role, CREW, place, number)
    return number


def _walk_ticks(a: str, b: str) -> int:
    try:
        tiles = get_map_manager().distance(a, b)
    except KeyError:
        return 1
    return max(1, min(_LONGEST, math.ceil((tiles / _WALK + 1) / TICK)))


def _board(flight: dict, crew: list[dict], round_no: int, why: str) -> None:
    """The crew walks back to its helicopter."""
    far = max((_walk_ticks(v["place"], flight["place"]) for v in crew), default=0)
    for v in crew:
        v["place"] = flight["place"]
    flight.update(phase="boarding", hold=far + 1)
    if crew:
        events.append(round_no, "aid_returning", actor="mainland", place=flight["place"],
                      text=f"{why} The Mainland's {flight['kind']} walk back to their "
                      "helicopter.", data={"reach": "village"})  # fmt: skip


def dismiss(kind: str | None, round_no: int) -> int:
    """Send home every crew (of ``kind``). Returns how many helicopters will leave."""
    found, people, count = all_(), visitors.all_(), 0
    for flight in found:
        if flight["phase"] == "boarding" or (kind and flight["kind"] != kind):
            continue
        _board(flight, [v for v in people if v["flight"] == flight["id"]], round_no,
               "They are dismissed.")  # fmt: skip
        count += 1
    visitors.save(people)
    _save(found)
    return count


def _step(flight: dict, crew: list[dict], round_no: int) -> None:
    if flight["phase"] == "landing":
        flight["phase"] = "working"
        if flight["role"] == "soldier":
            troops.act(crew, round_no)  # they spread out at once
            return
    if flight["role"] == "crate" or not crew:
        _board(flight, crew, round_no, "")
    elif round_no >= flight["until"]:
        _board(flight, crew, round_no, "Their time here is up.")
    elif flight["role"] != "soldier":
        before = crew[0]["place"]
        now = visitors.work(crew, round_no)
        if now is None:
            _board(flight, crew, round_no, "Their work is done.")
        else:
            flight["hold"] = WORK_TICKS if now == before else _walk_ticks(before, now)


def tick(round_no: int) -> bool:
    """One step of every helicopter's mission. True when something changed on the map."""
    found = all_()
    if not found:  # responders with no helicopter are from a save made before this design
        stranded = bool(visitors.all_())
        if stranded:
            visitors.save([])
        return stranded
    people, staying, changed = visitors.all_(), [], False
    for flight in found:
        crew = [v for v in people if v.get("flight") == flight["id"]]
        if flight["hold"] > 0:
            flight["hold"] -= 1
        elif flight["phase"] == "boarding":
            people = [v for v in people if v.get("flight") != flight["id"]]
            events.append(round_no, "aid_left", actor="mainland", place=flight["place"],
                          text="The Mainland's helicopter takes off and flies home.",
                          data={"reach": "village", "kind": flight["kind"]})  # fmt: skip
            changed = True
            continue
        else:
            was = (flight["phase"], [v["place"] for v in crew])
            _step(flight, crew, round_no)
            idle = flight["role"] == "soldier" and was == ("working", [v["place"] for v in crew])
            changed = changed or not idle
        staying.append(flight)
    visitors.save([v for v in people if any(f["id"] == v.get("flight") for f in staying)])
    _save(staying)
    return changed
