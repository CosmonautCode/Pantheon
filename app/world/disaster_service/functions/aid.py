"""Aid from the Mainland by helicopter (doc 35 section 2c).

The governor calls it at the Radio Station or the Government Hall; the Treasury pays; the island
needs a Helipad. It lands 2 hours later, unless a storm grounds it (it waits for the first hour
without one). The Overseer can send aid free, at once, even with no Helipad (it lands on the
Square). What comes is in ``KINDS``: four scripted visitors (``visitors.py``), who walk to their
work and back; the helicopter waits for them (``flights.py``). ``dismiss_aid`` sends them home.

State: ``world_state["aid_calls"]`` [{kind, due, free}].
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import events, town, world_state
from app.world.disaster_service.functions import flights
from app.world.economy_service import get_economy_manager
from app.world.map_service import get_map_manager

__all__ = ["DELAY", "KINDS", "TOOLS", "call_aid", "dismiss_aid", "flags", "on_round", "pad", "send"]

KINDS = {  # kind: (cost, the most hours they stay, role); four come in each helicopter
    "medics": (250, 24, "medic"),
    "firefighters": (300, 12, "firefighter"),
    "food": (150, 1, "crate"),
    "soldiers": (500, 48, "soldier"),
}
DELAY = 2


def pad() -> str:
    """Where the helicopter lands: the Helipad, else (the Overseer's aid only) the Square."""
    return "helipad" if get_map_manager().exists("helipad") else "square"


def _calls() -> list[dict]:
    return json.loads(world_state.get("aid_calls") or "[]")


def send(kind: str, round_no: int, free: bool = True) -> None:
    """The Overseer's aid (``free``) lands at once, storm or not, and starts work at once; a
    governor's paid call is queued and lands in 2 hours."""
    if free:
        _land(kind, round_no)
        return
    found = _calls()
    found.append({"kind": kind, "due": round_no + DELAY, "free": free})
    world_state.set_value("aid_calls", json.dumps(found))


async def call_aid(ctx: RunContext[TurnRun], kind: str) -> str:
    """As governor: call aid from the Mainland by helicopter, paid by the Treasury. medics
    (€250: treat the sick and hurt for a day), firefighters (€300: put out fires), food (€150:
    a crate of 40 food at the Helipad) or soldiers (€500: four soldiers with rifles who follow
    your orders for two days). It lands at the Helipad in about two hours.

    Args:
        kind: medics, firefighters, food or soldiers.
    """
    run = ctx.deps
    kind = kind.strip().lower()
    if kind not in KINDS:
        raise Refused(f"Aid is one of: {', '.join(KINDS)}.")
    if town.holder("mayor") != run.slug:
        raise Refused("Only the governor can call the Mainland for aid.")
    if not get_map_manager().exists("helipad"):
        raise Refused("There is nowhere for a helicopter to land. The island needs a Helipad.")
    cost = KINDS[kind][0]
    if get_economy_manager().treasury() < cost:
        raise Refused(f"The Treasury cannot pay the €{cost} it costs.")
    get_economy_manager().pay("treasury", "mainland", cost, f"Aid from the Mainland: {kind}")
    send(kind, run.round, free=False)
    events.record(run, "aid_called", f"Governor {agents.name_of(run.slug)} called the Mainland "
                  f"for {kind} (€{cost}). A helicopter is coming.",
                  data={"reach": "village", "kind": kind})  # fmt: skip
    return f"The Mainland answers: {kind} are on the way. About two hours."


def on_round(round_no: int, weather: str) -> list[str]:
    """Land the aid that is due. Returns the kinds that landed."""
    landed, waiting = [], []
    for call in _calls():
        if call["due"] > round_no:
            waiting.append(call)
            continue
        if weather == "storm":
            if not call.get("grounded"):
                events.append(round_no, "aid_grounded", actor="mainland", place=pad(),
                              text="The storm grounds the helicopter. It will come when it "
                              "passes.", data={"reach": "village"})  # fmt: skip
            waiting.append({**call, "grounded": True})
            continue
        _land(call["kind"], round_no)
        landed.append(call["kind"])
    world_state.set_value("aid_calls", json.dumps(waiting))
    return landed


def _land(kind: str, round_no: int) -> None:
    _cost, hours, role = KINDS[kind]
    where = pad()
    flights.land(kind, role, where, round_no + hours, round_no)
    name = get_map_manager().place(where).name
    events.append(round_no, "aid_landed", actor="mainland", place=where,
                  text=f"A helicopter lands at {name}: {kind} from the Mainland.",
                  data={"reach": "village", "kind": kind})  # fmt: skip


async def dismiss_aid(ctx: RunContext[TurnRun], kind: str) -> str:
    """As governor: send the Mainland's people home. They walk back to their helicopter and fly
    off.

    Args:
        kind: medics, firefighters, soldiers, or all.
    """
    run = ctx.deps
    kind = kind.strip().lower()
    if town.holder("mayor") != run.slug:
        raise Refused("Only the governor can dismiss the Mainland's people.")
    if kind not in (*KINDS, "all"):
        raise Refused("Dismiss medics, firefighters, soldiers or all.")
    count = flights.dismiss(None if kind == "all" else kind, run.round)
    if not count:
        raise Refused("None of them are here, or they are already leaving.")
    return "They salute and walk back to the helicopter."


def flags(run: TurnRun) -> set[str]:
    return {"has_aid"} if flights.all_() and town.holder("mayor") == run.slug else set()


TOOLS = (
    ToolDef(
        call_aid, tier="place", places=frozenset({"radio_station", "town_hall"}), minutes=10
    ),  # fmt: skip
    ToolDef(dismiss_aid, tier="situational", needs=frozenset({"has_aid"}), minutes=2),
)
