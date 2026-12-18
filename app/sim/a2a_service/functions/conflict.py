"""Conflict (doc 05 section 8, decision D9): possible, recorded, and judged by the Warden.

The world refuses: attacks in the Clinic, on the unconscious or detained, and repeats within
a pair's cooldown. A friend of the victim who sees it turns against the attacker.
"""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents, seeded
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.models import Body
from app.foundation.database_service.repositories import (
    bodies,
    events,
    items,
    social_links,
    world_state,
)
from app.mind.relationship_service import get_relationship_manager
from app.sim.a2a_service.functions import common, feelings
from app.world.disaster_service import get_disaster_manager
from app.world.economy_service import get_economy_manager
from app.world.needs_service import get_needs_manager

__all__ = ["COOLDOWNS", "TOOLS", "insult", "punch", "shove", "steal"]

COOLDOWNS = {"shove": 3, "punch": 6, "steal": 6, "insult": 1}
_HARM = frozenset({"regular", "boost", "reaction"})


def _victim(run: TurnRun, villager: str, kind: str) -> Body:
    if run.place == "clinic":
        raise Refused("Not in the Clinic. Nobody fights here.")
    body = common.here(run, villager)
    if body.place != run.place:
        raise Refused(f"{body.first_name} is too far away.")
    left = social_links.cooldown_left(run.slug, body.slug, kind, run.round)
    if left:
        raise Refused(f"You did that to {body.first_name} very recently. Cool down.")
    common.aim(run, body)
    social_links.set_cooldown(run.slug, body.slug, kind, run.round + COOLDOWNS[kind])
    return body


def _friends_see(run: TurnRun, victim: Body) -> None:
    rel = get_relationship_manager()
    for body in bodies.at_place(run.place):
        if body.slug in (run.slug, victim.slug) or body.status != "awake":
            continue
        with agents.use(body.slug):
            fond = rel.row(victim.slug)["feeling"] >= 40
        if fond:
            feelings.deed(body.slug, run.slug, "friend_harmed", run.round, "hurt my friend")


def _me(run: TurnRun) -> str:
    return agents.name_of(run.slug).split()[0]


def _zombie(run: TurnRun, villager: str, verb: str) -> str | None:
    """Doc 35: a blow at a zombie is a fight for your life, not a crime. It counts as one of the
    3 hits that put it down, and it may bite back (30%). ``None`` when it is no zombie."""
    slug = agents.slug_for(villager)
    disasters = get_disaster_manager()
    if slug is None or slug not in disasters.zombies():
        return None
    body = bodies.get(slug)
    if body is None or body.place != run.place:
        raise Refused(f"{villager} is not here.")
    bitten = disasters.zombie_hit(slug, run.slug, run.round)
    events.record(run, "fought_zombie", f"{_me(run)} fought off {body.first_name} (a zombie).",
                  target=slug)  # fmt: skip
    down = slug not in disasters.zombies()
    line = f"You {verb} {body.first_name}." + (" It goes down for good." if down else "")
    return line + (" It bit you. You feel the cold spreading." if bitten else "")


async def insult(ctx: RunContext[TurnRun], villager: str, text: str) -> str:
    """Insult a villager here, to their face.

    Args:
        villager: Who you insult.
        text: What you say.
    """
    run = ctx.deps
    body = _victim(run, villager, "insult")
    bodies.add_stats(body.slug, mood=-5)
    line = " ".join(text.split())[:300]
    events.record(
        run, "insulted", f'{_me(run)} insulted {body.first_name}: "{line}"', target=body.slug,
        data={"line": line, "deed": "insulted"},
    )  # fmt: skip
    return f"You insult {body.first_name}."


async def shove(ctx: RunContext[TurnRun], villager: str) -> str:
    """Shove a villager here.

    Args:
        villager: Who you shove.
    """
    run = ctx.deps
    if (fought := _zombie(run, villager, "shove")) is not None:
        return fought
    body = _victim(run, villager, "shove")
    bodies.add_stats(body.slug, health=-3, mood=-4)
    events.record(run, "shoved", f"{_me(run)} shoved {body.first_name}.", target=body.slug,
                  data={"deed": "shoved", "crime": True})  # fmt: skip
    _friends_see(run, body)
    if get_needs_manager().die_if_spent(body.slug, run.round, f"shoved by {_me(run)}"):
        return f"You shove {body.first_name}. {body.first_name} falls and does not get up."
    return f"You shove {body.first_name}."


async def punch(ctx: RunContext[TurnRun], villager: str) -> str:
    """Punch a villager here. It hurts them badly and it will be judged.

    Args:
        villager: Who you punch.
    """
    run = ctx.deps
    me = bodies.get(run.slug)
    if me is None or me.health < 30:
        raise Refused("You are too weak to fight.")
    if (fought := _zombie(run, villager, "punch")) is not None:
        return fought
    body = _victim(run, villager, "punch")
    bodies.add_stats(body.slug, health=-12, mood=-8)
    bodies.add_stats(run.slug, energy=-3)
    events.record(run, "punched", f"{_me(run)} punched {body.first_name}!", target=body.slug,
                  data={"deed": "punched", "crime": True})  # fmt: skip
    _friends_see(run, body)
    if get_needs_manager().die_if_spent(body.slug, run.round, f"beaten by {_me(run)}"):
        return f"You punch {body.first_name}. {body.first_name} falls and does not get up."
    return f"You punch {body.first_name}."


async def steal(ctx: RunContext[TurnRun], villager: str, what: str = "credits") -> str:
    """Try to steal from a villager here: up to €5, or one item. They may notice.

    Args:
        villager: Who you steal from.
        what: "cash" or the name of an item they carry.
    """
    run = ctx.deps
    body = _victim(run, villager, "steal")
    seed = world_state.get_int("seed", 7)
    noticed = seeded.chance(seed, run.round, 0.5, "steal", run.slug, body.slug)
    data: dict = {"victim": body.slug, "crime": True}
    money = ("cash", "money", "credits", "credit", "euros", "€", "pounds", "£")
    if what.strip().lower() in money:
        taken = min(5, body.credits)
        if taken <= 0:
            raise Refused(f"{body.first_name} has no cash.")
        get_economy_manager().transfer(body.slug, run.slug, taken, "Stolen cash")
        data["credits"], loot = taken, f"€{taken}"
    else:
        item_id = items.take_one(body.slug, what.strip().lower())
        if item_id is None:
            raise Refused(f"{body.first_name} carries no {what}.")
        items.move(item_id, run.slug, "hand")
        data["item"], data["item_id"] = what.strip().lower(), item_id  # returned at an arrest
        loot = f"a {what.strip().lower()}"
    if noticed:
        data["deed"] = "stolen_from"
        events.record(run, "stole", f"{_me(run)} stole {loot} from {body.first_name}!",
                      target=body.slug, data=data)  # fmt: skip
        return f"You take {loot}, but {body.first_name} sees you."
    events.record(run, "stole", f"{_me(run)} quietly stole {loot} from {body.first_name}.",
                  public=False, data=data)  # fmt: skip
    return f"You take {loot}. Nobody seems to notice."


TOOLS = (
    ToolDef(insult, minutes=1, kinds=_HARM),
    ToolDef(shove, minutes=1, kinds=_HARM),
    ToolDef(punch, minutes=2, kinds=_HARM),
    ToolDef(steal, minutes=3, kinds=_HARM),
)
