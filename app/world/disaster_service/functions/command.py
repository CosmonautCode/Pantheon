"""The governor commands the Mainland's people (doc 35 section 2c): who tells them that help has
come, and the tools to direct the crews and to send them home. Soldiers take their orders with
``order_troops`` (``troops.py``)."""

from __future__ import annotations

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town
from app.world.disaster_service.functions import flights, visitors
from app.world.map_service import get_map_manager

__all__ = ["TOOLS", "alert", "direct_aid", "dismiss_aid", "flags", "todo"]

_HOW = {
    "medics": "direct_aid sends them to the people who need care",
    "firefighters": "direct_aid sends them to a fire",
    "soldiers": "order_troops tells them what to do (spread, patrol, guard, arrest, "
    "enforce_curfew, clear, shoot)",
}


def alert(kind: str, round_no: int) -> dict[str, str]:
    """The Overseer sent ``kind``: the governor is told at once, and woken if asleep. Returns
    ``{governor: the message}`` when there is something to decide."""
    governor = town.holder("mayor")
    body = bodies.get(governor) if governor else None
    if body is None or body.is_dead or body.status in ("zombie", "away"):
        return {}
    if kind not in _HOW:
        text = f"The Mainland has sent {kind}: it is for the island, to share as you see fit."
    else:
        text = (f"The Mainland has sent {kind}. They are under your control. Direct them "
                f"({_HOW[kind]}) or send them away (dismiss_aid).")  # fmt: skip
    events.append(round_no, "aid_alert", actor="mainland", target=governor, public=False,
                  text=text, data={"kind": kind})  # fmt: skip
    if kind not in _HOW:
        return {}
    if body.status == "asleep":
        bodies.update(governor, status="awake", status_until=None)
    return {governor: text}


def _crews() -> list[dict]:
    """The crews that can still be directed or sent home."""
    return [f for f in flights.all_() if f["role"] != "crate" and f["phase"] != "boarding"]


def _refuse_unless_governor(slug: str) -> None:
    if town.holder("mayor") != slug:
        raise Refused("The Mainland's people take orders only from the governor.")


async def direct_aid(ctx: RunContext[TurnRun], kind: str, place: str) -> str:
    """As governor: send the Mainland's medics or firefighters to a place. They work there
    first, then go wherever else they are needed. (Soldiers: order_troops.)

    Args:
        kind: medics or firefighters.
        place: Where they must go.
    """
    run, maps = ctx.deps, get_map_manager()
    _refuse_unless_governor(run.slug)
    kind = kind.strip().lower()
    if kind == "soldiers":
        raise Refused("Soldiers take their orders with order_troops.")
    target = maps.resolve(place)
    if target is None:
        raise Refused(f"There is no place called {place}.")
    if maps.boarded(target):
        raise Refused("It is boarded up from inside. They cannot get in.")
    if not flights.direct(kind, target):
        raise Refused(f"There are no {kind} here to direct.")
    name = maps.place(target).name
    events.record(run, "aid_directed", f"Governor {agents.name_of(run.slug)} sent the Mainland's "
                  f"{kind} to {name}.", data={"reach": "village"})  # fmt: skip
    return f"The {kind} set off for {name}."


async def dismiss_aid(ctx: RunContext[TurnRun], kind: str) -> str:
    """As governor: send the Mainland's people home. They walk back to their helicopter and fly
    off.

    Args:
        kind: medics, firefighters, soldiers, or all.
    """
    run = ctx.deps
    _refuse_unless_governor(run.slug)
    kind = kind.strip().lower()
    if kind not in (*_HOW, "all"):
        raise Refused("Dismiss medics, firefighters, soldiers or all.")
    if not flights.dismiss(None if kind == "all" else kind, run.round):
        raise Refused("None of them are here, or they are already leaving.")
    return "They salute and walk back to the helicopter."


def flags(run: TurnRun) -> set[str]:
    return {"has_aid"} if town.holder("mayor") == run.slug and _crews() else set()


def todo(slug: str) -> list[str]:
    """For the governor, while they are here: who waits for orders, and where they are."""
    if town.holder("mayor") != slug or not (crews := _crews()):
        return []
    maps, people, lines = get_map_manager(), visitors.all_(), []
    for crew in crews:
        places = {v["place"] for v in people if v["flight"] == crew["id"]}
        at = ", ".join(sorted(p.name for key in places if (p := maps.place(key))))
        lines.append(f"The Mainland's {crew['kind']} are under your control, now at {at}: "
                     f"{_HOW[crew['kind']]}; dismiss_aid sends them home.")  # fmt: skip
    return lines


TOOLS = (
    ToolDef(direct_aid, tier="situational", needs=frozenset({"has_aid"}), minutes=2),
    ToolDef(dismiss_aid, tier="situational", needs=frozenset({"has_aid"}), minutes=2),
)
