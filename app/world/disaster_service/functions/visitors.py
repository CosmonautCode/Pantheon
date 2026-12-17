"""The Mainland's responders (doc 35 section 2c): scripted visitors, not villagers. They have no
body, take no model turns and are never counted as villagers. They come four to a helicopter
(``flights.py``) and walk from it to their work and back.

- medics go where the most sick or hurt villagers are and treat them (health +25 a step, cured)
  until nobody needs care. They cannot cure the outbreak (Q4-2).
- firefighters go to the biggest fire and bring it down, then to the next, until all are out.
- soldiers follow the governor's orders (``troops.py``).

The food aid is a crate: a villager there opens it (``open_crate``) and takes 4 food; 40 in all.

State: ``world_state["visitors"]`` [{id, flight, role, place}] and ``world_state["aid_crate"]``.
"""

from __future__ import annotations

import json
import math

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, items, world_state
from app.world.disaster_service.functions import fire
from app.world.map_service import get_map_manager

__all__ = [
    "CRATE", "DOUSE", "TICK", "TOOLS", "all_", "arrive", "at", "drop_crate", "flags", "open_crate",
    "save", "walk_ticks", "work",
]  # fmt: skip

CRATE, TAKE = 40, 4
_WALK, _LONGEST = 3.2, 10  # tiles a second (the viewer's walkers), most ticks a walk may take
TICK = 2.0  # seconds a step of a mission
DOUSE, HEAL = 5, 25  # a firefighter's part of one step of work; a patient's gain from one
_FOOD = ("bread", "fish", "apple", "bread")
_LOOKS = {"medic": "medics in white", "firefighter": "firefighters in red helmets",
          "soldier": "soldiers with rifles"}  # fmt: skip


def all_() -> list[dict]:
    return json.loads(world_state.get("visitors") or "[]")


def save(found: list[dict]) -> None:
    world_state.set_value("visitors", json.dumps(found))


def arrive(role: str, count: int, place: str, flight: int = 0) -> None:
    found = all_()
    start = max((v["id"] for v in found), default=0)
    found += [{"id": start + n, "flight": flight, "role": role, "place": place}
              for n in range(1, count + 1)]  # fmt: skip
    save(found)


def walk_ticks(a: str, b: str) -> int:
    """How many steps of a mission the walk from ``a`` to ``b`` takes."""
    try:
        tiles = get_map_manager().distance(a, b)
    except KeyError:
        return 1
    return max(1, min(_LONGEST, math.ceil((tiles / _WALK + 1) / TICK)))


def at(place: str) -> str | None:
    """Who of the Mainland's people stand here, in words (for the villagers' view)."""
    roles = [v["role"] for v in all_() if v["place"] == place]
    if not roles:
        return None
    parts = [f"{roles.count(r)} {_LOOKS[r]}" for r in dict.fromkeys(roles)]
    return "From the Mainland, here: " + ", ".join(parts) + "."


def _needs_care(body) -> bool:
    return (
        not body.is_dead
        and body.status not in ("zombie", "away")
        and (body.sick or body.health < 70)
        and not get_map_manager().boarded(body.place)
    )


def _patients() -> dict[str, list]:
    found: dict[str, list] = {}
    for body in bodies.all_bodies():
        if _needs_care(body):
            found.setdefault(body.place, []).append(body)
    return found


def _job(role: str, here: str) -> str | None:
    """Where the crew is needed now: it finishes the place it is at before the next one."""
    found = {p: len(b) for p, b in _patients().items()} if role == "medic" else fire.burning()
    if not found:
        return None
    return here if here in found else max(found, key=found.get)


def work(crew: list[dict], round_no: int) -> str | None:
    """One step of a medic or firefighter crew. Returns where they now are (a new place: they
    walk there first), or ``None`` when nothing is left to do."""
    role, here = crew[0]["role"], crew[0]["place"]
    where = _job(role, here)
    if where is None or where != here:
        for v in crew:
            v["place"] = where or here
        return where
    if role == "firefighter":
        if fire.douse(here, DOUSE * len(crew)) <= 0:
            fire.stop(here, round_no, "put out by the Mainland's firefighters")
        return here
    treated = _patients().get(here, [])
    for body in treated:
        bodies.add_stats(body.slug, health=HEAL)
        bodies.update(body.slug, sick=False)
    names = ", ".join(b.first_name for b in treated)
    events.append(round_no, "medics_treated", actor="mainland", place=here,
                  text=f"The Mainland's medics treated {names}.")  # fmt: skip
    return here


def drop_crate(place: str) -> None:
    crate = json.loads(world_state.get("aid_crate") or "{}")
    left = int(crate.get("left", 0)) + CRATE
    world_state.set_value("aid_crate", json.dumps({"place": place, "left": left}))


async def open_crate(ctx: RunContext[TurnRun]) -> str:
    """Open the Mainland's food crate here and take 4 food."""
    run = ctx.deps
    crate = json.loads(world_state.get("aid_crate") or "{}")
    if crate.get("place") != run.place or int(crate.get("left", 0)) <= 0:
        raise Refused("There is no food crate here, or it is empty.")
    take = min(TAKE, int(crate["left"]))
    for n in range(take):
        items.add(_FOOD[n % len(_FOOD)], run.slug)
    crate["left"] = int(crate["left"]) - take
    world_state.set_value("aid_crate", json.dumps(crate))
    events.record(run, "opened_crate", f"{agents.name_of(run.slug).split()[0]} took food from "
                  "the Mainland's crate.", data={"left": crate["left"]})  # fmt: skip
    return f"You take {take} food. {crate['left']} left in the crate."


def flags(run: TurnRun) -> set[str]:
    crate = json.loads(world_state.get("aid_crate") or "{}")
    here = crate.get("place") == run.place and int(crate.get("left", 0)) > 0
    return {"crate_here"} if here else set()


TOOLS = (ToolDef(open_crate, tier="situational", needs=frozenset({"crate_here"}), minutes=5),)
