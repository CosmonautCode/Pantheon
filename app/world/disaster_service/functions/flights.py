"""The Mainland's helicopters on the island (doc 35 section 2c). A helicopter waits where it
landed until its work is done: its crew of four gets out, walks to the job, works, walks back,
boards, and only then does it fly off.

This runs in real time, a ``tick`` every ``TICK`` seconds (the turn engine's ``missions.py``), not
once an hour, so a fire is fought while you watch. ``hold`` counts the ticks a step takes: the
landing, a walk along the paths, a round of work.

A crew goes home when nothing is left to do, when its time is up, or when it is dismissed (the
governor's ``dismiss_aid``, the Overseer's recall). Soldiers have no end of their own.

State: ``world_state["flights"]`` [{id, kind, role, place, until, phase, hold, post}], with phase
``landing``, ``working`` or ``boarding``; ``post``: where the governor sent them (until there).
"""

from __future__ import annotations

import json

from app.foundation.database_service.repositories import events, world_state
from app.world.disaster_service.functions import manhunt, troops, visitors

__all__ = ["CREW", "TICK", "all_", "direct", "dismiss", "land", "tick"]

CREW, TICK = 4, visitors.TICK
LANDING, WORK_TICKS = 5, 2  # ticks for the flight in (about 9 s), and for a step of work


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


def _board(flight: dict, crew: list[dict], round_no: int, why: str) -> None:
    """The crew walks back to its helicopter."""
    far = max((visitors.walk_ticks(v["place"], flight["place"]) for v in crew), default=0)
    for v in crew:
        v["place"] = flight["place"]
    landing = flight["hold"] if flight["phase"] == "landing" else 0  # it must land first
    flight.update(phase="boarding", hold=landing + far + 1)
    if crew:
        events.append(round_no, "aid_returning", actor="mainland", place=flight["place"],
                      text=f"{why} The Mainland's {flight['kind']} walk back to their "
                      "helicopter.", data={"reach": "village"})  # fmt: skip


def direct(kind: str, place: str) -> bool:
    """Send every medic or firefighter crew of ``kind`` to ``place`` next. False: none here."""
    found, sent = all_(), False
    for flight in found:
        if flight["kind"] != kind or flight["phase"] == "boarding":
            continue
        flight["post"], sent = place, True
        if flight["phase"] == "working":
            flight["hold"] = 0  # they leave what they are doing
    _save(found)
    return sent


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


def _step(flight: dict, crew: list[dict], round_no: int, playing: bool) -> bool:
    """One step of a crew. True when soldiers fired at someone they hunt."""
    if flight["phase"] == "landing":
        flight["phase"] = "working"
        if flight["role"] == "soldier":
            troops.land(crew, round_no)  # they clear the place, then spread out at once
            return False
    if flight["role"] == "crate" or not crew:
        _board(flight, crew, round_no, "")
    elif round_no >= flight["until"]:
        _board(flight, crew, round_no, "Their time here is up.")
    elif flight["role"] == "soldier":
        return playing and manhunt.step(crew, round_no)
    else:
        before, post = crew[0]["place"], flight.pop("post", None)
        if post and post != before:  # the governor's order comes first
            for v in crew:
                v["place"] = post
            flight["hold"] = visitors.walk_ticks(before, post)
            return False
        now = visitors.work(crew, round_no)
        if now is None:
            _board(flight, crew, round_no, "Their work is done.")
        else:
            flight["hold"] = WORK_TICKS if now == before else visitors.walk_ticks(before, now)
    return False


def tick(round_no: int, playing: bool = True) -> bool:
    """One step of every helicopter's mission. True when something changed on the map. Soldiers
    hunt nobody while the world is paused (``playing`` False)."""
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
            fired = _step(flight, crew, round_no, playing)
            idle = flight["role"] == "soldier" and was == ("working", [v["place"] for v in crew])
            changed = changed or fired or not idle
        staying.append(flight)
    visitors.save([v for v in people if any(f["id"] == v.get("flight") for f in staying)])
    _save(staying)
    return changed
