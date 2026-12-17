"""Evacuation (doc 35 section 2d, G11): leaving the island for good.

How it starts depends on the government: in a democracy by a passed ``evacuate`` proposal; under
emergency rule the governor orders it (staying is then a crime); in a dictatorship the ruler
decrees it and nobody may stay (everyone boards). A villager boards with ``board_evacuation``
or stays with ``stay_behind`` (not in a dictatorship).

Who has boarded leaves by helicopter (needs a Helipad: 4 a flight, a flight every 2 hours, €100
from the Treasury) or free on the 06:00 boat. Leaving makes a villager ``away``. When the last
villager has left, the world ends with the evacuation as its reason.

State: ``world_state["evacuation"]`` {round, forced, crime, boarding: [], staying: [], left: []}.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager
from app.world.village_service import get_village_manager

__all__ = [
    "FLIGHT", "SEATS", "TOOLS", "board_evacuation", "flags", "on_round", "order_evacuation",
    "start", "state", "stay_behind", "todo",
]  # fmt: skip

SEATS, FLIGHT = 4, 100


def state() -> dict | None:
    raw = world_state.get("evacuation")
    return json.loads(raw) if raw else None


def _save(found: dict) -> None:
    world_state.set_value("evacuation", json.dumps(found))


def start(round_no: int, by: str | None, forced: bool, crime: bool) -> None:
    if state():
        return
    _save({"round": round_no, "forced": forced, "crime": crime, "boarding": [], "staying": [],
           "left": []})  # fmt: skip
    how = "Everyone must leave." if forced else "Board, or choose to stay."
    who = f"Governor {agents.name_of(by)}" if by else "The village"
    events.append(round_no, "evacuation_ordered", actor=by or "clerk", place="town_hall",
                  text=f"{who} has ordered the island evacuated. {how} The helicopter and the "
                  "morning boat will take everyone who boards.",
                  data={"reach": "village"})  # fmt: skip


async def order_evacuation(ctx: RunContext[TurnRun], reason: str) -> str:
    """As governor under emergency rule or as ruler: order the island evacuated. Under a
    dictatorship nobody may stay; under emergency rule staying is a crime.

    Args:
        reason: Why.
    """
    run = ctx.deps
    regime = json.loads(world_state.get("nations") or "{}").get("halden", {}).get("regime")
    if town.holder("mayor") != run.slug or regime not in ("emergency rule", "dictatorship"):
        raise Refused("Only a governor under emergency rule or a ruler can order this. In a "
                      "democracy the village votes (an 'evacuate' proposal).")  # fmt: skip
    start(run.round, run.slug, forced=regime == "dictatorship", crime=True)
    return f"The evacuation is ordered: {reason.strip()}"


async def board_evacuation(ctx: RunContext[TurnRun]) -> str:
    """Leave the island in the evacuation, for good: you take the next helicopter or boat."""
    run, found = ctx.deps, state()
    if not found:
        raise Refused("There is no evacuation.")
    found["staying"] = [s for s in found["staying"] if s != run.slug]
    if run.slug not in found["boarding"]:
        found["boarding"].append(run.slug)
    _save(found)
    events.record(run, "boarded", f"{agents.name_of(run.slug).split()[0]} will leave the island.")
    return "You will leave on the next helicopter or the morning boat."


async def stay_behind(ctx: RunContext[TurnRun]) -> str:
    """Refuse to leave the island in the evacuation."""
    run, found = ctx.deps, state()
    if not found:
        raise Refused("There is no evacuation.")
    if found["forced"]:
        raise Refused("Nobody may stay: the ruler's decree. You will be taken to the transport.")
    found["boarding"] = [s for s in found["boarding"] if s != run.slug]
    found["staying"] = sorted({*found["staying"], run.slug})
    _save(found)
    kind = "refused_evacuation" if found["crime"] else "stays_behind"
    events.record(run, kind, f"{agents.name_of(run.slug).split()[0]} refuses to leave the "
                  "island.", target="village")  # fmt: skip
    return "You stay." + (" Staying is against the order: it is a crime." if found["crime"] else "")


def _leave(slugs: list[str], how: str, round_no: int, found: dict) -> None:
    for slug in slugs:  # away: no turns, no needs, not a resident (doc 34 housing)
        bodies.update(slug, status="away", status_until=None)
        found["left"].append(slug)
    found["boarding"] = [s for s in found["boarding"] if s not in slugs]
    names = ", ".join(agents.name_of(s).split()[0] for s in slugs)
    events.append(round_no, "evacuated", actor="mainland", text=f"{names} left the island by "
                  f"{how}.", data={"reach": "village", "who": slugs})  # fmt: skip


def on_round(round_no: int) -> None:
    found = state()
    if not found:
        return
    living = [b for b in bodies.all_bodies() if not b.is_dead and b.status not in ("away", "zombie")
              and not agents.is_player(b.slug)]  # fmt: skip
    if found["forced"]:
        found["boarding"] = [b.slug for b in living]
    waiting = [s for s in found["boarding"] if any(b.slug == s for b in living)]
    found["boarding"] = waiting
    if waiting and village_time.hour_of(round_no) == 6 and get_village_manager().boat_docked():
        _leave(list(waiting), "the morning boat", round_no, found)
    elif waiting and get_map_manager().exists("helipad") and round_no % 2 == 0:
        economy = get_economy_manager()
        if economy.treasury() >= FLIGHT:
            economy.pay("treasury", "mainland", FLIGHT, "An evacuation flight")
            _leave(waiting[:SEATS], "helicopter", round_no, found)
    _save(found)


def flags(run: TurnRun) -> set[str]:
    found = state()
    if not found or run.slug in found["left"]:
        return set()
    return {"evacuating"}


def todo(slug: str) -> list[str]:
    found = state()
    if not found or slug in found["left"] or slug in found["staying"]:
        return []
    if slug in found["boarding"]:
        return ["You have boarded: you leave on the next helicopter or the 06:00 boat."]
    return ["The island is being evacuated: board_evacuation to leave for good, or "
            "stay_behind." + (" Staying is a crime." if found["crime"] else "")]  # fmt: skip


TOOLS = (
    ToolDef(board_evacuation, tier="situational", needs=frozenset({"evacuating"}), minutes=5),
    ToolDef(stay_behind, tier="situational", needs=frozenset({"evacuating"}), minutes=2),
    ToolDef(order_evacuation, tier="place", places=frozenset({"town_hall"}), minutes=10),
)
