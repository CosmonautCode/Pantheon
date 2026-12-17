"""What villagers can do in the outbreak (doc 35 section 4): board up their home, and know who is
infected or turned. Boarding up works at any time: it keeps everyone else out, and whoever is
inside in, until someone inside takes the boards down. Fighting a zombie is an ordinary punch or
shove (``conflict.py`` sends it to ``outbreak.on_punch``) or a shot (``panic.py``)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import ANY_TURN, Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events
from app.world.disaster_service.functions import outbreak, panic
from app.world.map_service import get_map_manager

__all__ = ["TOOLS", "board_up_home", "flags", "seen", "todo", "unboard_home"]


async def board_up_home(ctx: RunContext[TurnRun]) -> str:
    """Nail boards over your windows and door, from inside your home. Nobody gets in, no zombie
    can reach you, and nobody inside can leave until you unboard_home."""
    run, maps = ctx.deps, get_map_manager()
    me = bodies.get(run.slug)
    if me is None or run.place != me.home_place or not run.place.startswith("home_"):
        raise Refused("You can only board up your own home, from inside.")
    if maps.boarded(run.place):
        raise Refused("It is boarded up already.")
    if outbreak.zombies_at(run.place):
        raise Refused("There is a zombie inside with you! Get out, or put it down first.")
    maps.board(run.place, run.round)
    events.record(run, "boarded_up", f"{agents.name_of(run.slug).split()[0]} boarded up "
                  f"{maps.place(run.place).name}.")  # fmt: skip
    return ("You nail boards over the windows and the door. Nothing gets in. You cannot leave "
            "until you take them down (unboard_home). Stay quiet.")  # fmt: skip


async def unboard_home(ctx: RunContext[TurnRun]) -> str:
    """Take the boards off the windows and the door, so people can come and go again."""
    run, maps = ctx.deps, get_map_manager()
    if not maps.boarded(run.place):
        raise Refused("There are no boards here.")
    maps.unboard(run.place)
    events.record(run, "unboarded", f"{agents.name_of(run.slug).split()[0]} took the boards off "
                  f"{maps.place(run.place).name}.")  # fmt: skip
    return "You pull the boards down. The door opens again."


def flags(run: TurnRun) -> set[str]:
    maps, me = get_map_manager(), bodies.get(run.slug)
    found = set()
    if maps.boarded(run.place):
        found.add("boarded_in")
    elif me is not None and run.place == me.home_place and run.place.startswith("home_"):
        found.add("can_board_up")
    if outbreak.zombies_at(run.place) and panic.gun_of(run.slug):
        found.add("can_shoot_zombie")
    return found


def seen(place: str, viewer: str) -> list[str]:
    """Lines for a villager at ``place``: zombies here, and the infected who look ill."""
    turned, bitten, lines = outbreak.zombies(), outbreak.infected(), []
    if not turned and not bitten:
        return lines
    for body in bodies.at_place(place):
        if body.slug == viewer:
            continue
        if body.slug in turned:
            lines.append(f"{body.name} is a zombie: grey skin, empty eyes, coming at the living. "
                         "1 shot or 3 punches put it down. Punching risks bites.")  # fmt: skip
        elif body.slug in bitten:
            lines.append(f"{body.first_name} looks grey and is sweating.")
    return lines


def _prowling() -> str:
    """Where the zombies are, for everyone: they are hard to miss."""
    maps = get_map_manager()
    places = {b.place for s in outbreak.zombies() if (b := bodies.get(s))}
    return ", ".join(sorted(p.name for key in places if (p := maps.place(key))))


def todo(slug: str) -> list[str]:
    body, maps, lines = bodies.get(slug), get_map_manager(), []
    if body is None:
        return lines
    if (line := panic.danger(slug)) is not None:
        lines.append(line)
    if slug in outbreak.infected():
        lines.append("You were bitten. You will turn within the hour, and there is no cure. Say "
                     "goodbye, hide, or ask to be put down.")  # fmt: skip
    turned = outbreak.zombies()
    if maps.boarded(body.place):
        lines.append("Your home is boarded up: nothing gets in, and you cannot leave until you "
                     "unboard_home. " + ("Zombies are still out there." if turned else
                                         "Nobody has seen a zombie now."))  # fmt: skip
    if turned and slug not in turned:
        lines.append(f"Zombies are at: {_prowling()}. Keep away from there. They follow noise: "
                     "speak softly, avoid fights. The safest place is your own home, boarded up "
                     "(board_up_home), with food inside.")  # fmt: skip
    return lines


TOOLS = (
    ToolDef(board_up_home, tier="situational", needs=frozenset({"can_board_up"}), minutes=5,
            kinds=ANY_TURN),
    ToolDef(unboard_home, tier="situational", needs=frozenset({"boarded_in"}), minutes=5,
            kinds=ANY_TURN),
)  # fmt: skip
