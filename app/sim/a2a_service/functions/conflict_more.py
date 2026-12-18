"""More conflict (doc 05 section 8): defend and flee in a reaction, break in, vandalise.
Locks for one's own door live here too, since breaking in needs them.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, seeded, village_time
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import (
    bodies,
    events,
    public,
    world_state,
)
from app.world.map_service import get_map_manager

__all__ = ["TOOLS", "break_in", "defend", "flee", "lock_door", "unlock_door", "vandalise"]

_ATTACKS = {"shoved": 3, "punched": 12}


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


def _last_attack(run: TurnRun) -> dict | None:
    found = [e for e in events.of_round(run.round)
             if e["target"] == run.slug and e["kind"] in _ATTACKS]  # fmt: skip
    return found[-1] if found else None


async def defend(ctx: RunContext[TurnRun]) -> str:
    """Right after being attacked: guard yourself, so the blow does half the harm."""
    run = ctx.deps
    attack = _last_attack(run)
    if attack is None:
        raise Refused("Nobody has attacked you just now.")
    healed = _ATTACKS[attack["kind"]] // 2
    bodies.add_stats(run.slug, health=healed)
    attacker = agents.name_of(attack["actor"]).split()[0]
    events.record(run, "defended", f"{_me(run)} blocked {attacker}'s blow.", target=attack["actor"])
    return f"You take the blow on your arm. You lose only half as much (+{healed} health back)."


async def flee(ctx: RunContext[TurnRun]) -> str:
    """Run home, away from trouble."""
    run = ctx.deps
    me = bodies.get(run.slug)
    if me is None or run.place == me.home_place:
        raise Refused("You are already home.")
    maps = get_map_manager()
    if maps.boarded(me.home_place):  # doc 35
        raise Refused("Your home is boarded up from inside. Run somewhere else (go_to).")
    origin = run.place
    bodies.update(run.slug, place=me.home_place)
    run.place = me.home_place
    events.record(run, "fled", f"{me.first_name} ran off.", place=origin,
                  data={"from": origin, "to": me.home_place})  # fmt: skip
    return "You run home."


async def lock_door(ctx: RunContext[TurnRun]) -> str:
    """Lock your front door. Nobody can come in while you are out."""
    bodies.update(ctx.deps.slug, home_locked=True)
    return "Your door is locked."


async def unlock_door(ctx: RunContext[TurnRun]) -> str:
    """Unlock your front door."""
    bodies.update(ctx.deps.slug, home_locked=False)
    return "Your door is open."


async def break_in(ctx: RunContext[TurnRun], house: str | int) -> str:
    """Force your way into someone's locked house. It is a crime; someone may see you.

    Args:
        house: Whose house, e.g. "Moba's house" (or its number).
    """
    run = ctx.deps
    text = str(house).strip()
    key = get_map_manager().resolve(f"house {text}" if text.isdigit() else text) or ""
    number = int(key.removeprefix("home_")) if key.removeprefix("home_").isdigit() else None
    owner = next((b for b in bodies.all_bodies() if number and b.home == number), None)
    if owner is None or owner.slug == run.slug:
        raise Refused("That is not someone else's house.")
    if not owner.home_locked:
        raise Refused("The door is not locked. You could simply walk in.")
    maps = get_map_manager()
    if maps.boarded(owner.home_place):  # doc 35
        raise Refused("It is boarded up from inside. There is no way in.")
    minutes = maps.walk_minutes(run.place, owner.home_place)
    run.spend(minutes)
    bodies.update(run.slug, place=owner.home_place)
    run.place = owner.home_place
    night = village_time.is_night(run.round)
    seen = seeded.chance(world_state.get_int("seed", 7), run.round, 0.25 if night else 0.6,
                         "break_in", run.slug)  # fmt: skip
    where = maps.place(owner.home_place)
    house = where.name if where else f"house {number}"
    text = f"{_me(run)} broke into {house}."
    data = {"victim": owner.slug, "crime": True, "seen_as": text if seen else None}
    events.record(run, "broke_in", text, public=seen, data=data)
    return f"You force the door of {house}." + (" Someone saw you." if seen else "")


async def vandalise(ctx: RunContext[TurnRun], project_id: int) -> str:
    """Damage a joint project: it loses 3 parts. It is a crime.

    Args:
        project_id: The project's number.
    """
    run = ctx.deps
    project = public.get_project(project_id)
    if not project or project["status"] != "open":
        raise Refused(f"There is no open project #{project_id}.")
    lost = min(3, project["parts_have"])
    if lost <= 0:
        raise Refused("There is nothing to damage yet.")
    public.contribute(project_id, run.slug, -lost, 0)
    events.record(
        run, "vandalised", f"{_me(run)} damaged the project \"{project['name']}\".",
        data={"victim": project["starter"], "crime": True, "project": project_id},
    )  # fmt: skip
    return f"You pull {lost} parts loose from {project['name']}."


_HOME = frozenset({"home"})
TOOLS = (
    ToolDef(defend, minutes=0, kinds=frozenset({"reaction"})),
    ToolDef(flee, minutes=5, kinds=frozenset({"reaction", "regular"})),
    ToolDef(lock_door, tier="place", places=_HOME, needs=frozenset({"at_own_home"}), minutes=0),
    ToolDef(unlock_door, tier="place", places=_HOME, needs=frozenset({"at_own_home"}),
            minutes=0),
    ToolDef(break_in, minutes=10, kinds=REGULAR_ONLY),
    ToolDef(vandalise, tier="place", places=frozenset({"square", "workshop"}), minutes=10,
            kinds=REGULAR_ONLY),
)  # fmt: skip
