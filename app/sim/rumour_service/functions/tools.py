"""Using what you know: to their face (``confront``), or for money (``blackmail``, a crime). And
what a villager reads each turn about the stories they know.

State: ``world_state["blackmail"]`` [{id, from, to, amount, due, rumour, status}].
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import REGULAR_ONLY, Refused, ToolDef, TurnRun
from app.foundation.common_service.text_budget import estimate_tokens
from app.foundation.database_service.repositories import events, rumours, world_state
from app.mind.relationship_service import get_relationship_manager
from app.sim.a2a_service import get_a2a_manager
from app.sim.rumour_service.functions import spread
from app.world.economy_service import get_economy_manager

__all__ = ["TOOLS", "answer_blackmail", "blackmail", "confront", "flags", "on_round", "todo"]

SHOWN = 3  # stories told to a villager each turn
_LONGEST = 90  # characters of each
_ROOM = 70  # tokens for all of them


def _first(slug: str) -> str:
    return agents.name_of(slug).split()[0]


def _demands() -> list[dict]:
    return json.loads(world_state.get("blackmail") or "[]")


def _save(found: list[dict]) -> None:
    world_state.set_value("blackmail", json.dumps(found[-60:]))


def _demand_on(slug: str) -> dict | None:
    return next((d for d in _demands() if d["to"] == slug and d["status"] == "open"), None)


def _close(demand: dict, status: str) -> None:
    _save([{**d, "status": status} if d["id"] == demand["id"] else d for d in _demands()])


def _known(slug: str, round_no: int) -> list[dict]:
    return rumours.known_by(slug, since=round_no - spread.ALIVE)


def _against(slug: str, other: str, round_no: int) -> dict:
    """The worst thing ``slug`` knows about ``other``. Raises ``Refused`` when there is none."""
    found = [s for s in _known(slug, round_no) if s["about"] == other
             and (s["sign"] < 0 or s["secret"])]  # fmt: skip
    if not found:
        raise Refused(f"You know nothing against {_first(other)}.")
    return max(found, key=lambda s: s["weight"] * s["belief"])


def _sours(victim: str, by: str, trust: int, feeling: int, reason: str, round_no: int) -> None:
    with agents.use(victim):
        get_relationship_manager().apply(by, trust, feeling, kind="threatened", reason=reason,
                                         round_no=round_no)  # fmt: skip


async def confront(ctx: RunContext[TurnRun], villager: str) -> str:
    """Tell a villager to their face what you know about them, in private.

    Args:
        villager: Who.
    """
    run = ctx.deps
    body = await get_a2a_manager().reach(run, villager)
    story = _against(run.slug, body.slug, run.round)
    seen_as = f"{_first(run.slug)} took {body.first_name} aside."
    events.record(run, "confronted", f"{_first(run.slug)} took {body.first_name} aside and said: "
                  f"I know about it. {story['text']}", target=body.slug, public=False,
                  data={"rumour": story["id"], "seen_as": seen_as})  # fmt: skip
    _sours(body.slug, run.slug, 0, -5, "confronted me", run.round)
    return f"You said it to {body.first_name}'s face. Now see what they answer."


async def blackmail(ctx: RunContext[TurnRun], villager: str, amount: int, hours: int) -> str:
    """Demand money to keep quiet about what you know. It is a crime.

    Args:
        villager: Who must pay.
        amount: How much, in euros.
        hours: How long they have (6 to 72).
    """
    run = ctx.deps
    body = await get_a2a_manager().reach(run, villager)
    story = _against(run.slug, body.slug, run.round)
    if not 1 <= amount <= 500 or not 6 <= hours <= 72:
        raise Refused("Demand €1 to €500, within 6 to 72 hours.")
    if _demand_on(body.slug):
        raise Refused(f"{body.first_name} has a demand to answer already.")
    due, found = run.round + hours, _demands()
    _save([*found, {"id": (found[-1]["id"] if found else 0) + 1, "from": run.slug,
                    "to": body.slug, "amount": amount, "due": due, "rumour": story["id"],
                    "status": "open"}])  # fmt: skip
    events.record(run, "blackmailed", f"{_first(run.slug)} demanded €{amount} from "
                  f"{body.first_name} by {village_time.label(due)}, or everyone hears this: "
                  f"{story['text']}", target=body.slug, public=False,
                  data={"crime": True, "victim": body.slug, "rumour": story["id"]})  # fmt: skip
    _sours(body.slug, run.slug, -20, -25, "blackmailed me", run.round)
    return f"{body.first_name} has until {village_time.label(due)} to pay you €{amount}."


async def answer_blackmail(ctx: RunContext[TurnRun], pay: bool) -> str:
    """Answer the demand made of you: pay, or refuse and risk that it is told.

    Args:
        pay: True to pay, False to refuse.
    """
    run = ctx.deps
    demand = _demand_on(run.slug)
    if demand is None:
        raise Refused("Nobody demands anything of you.")
    who, amount = _first(demand["from"]), demand["amount"]
    if pay:
        get_economy_manager().pay(run.slug, demand["from"], amount, "Hush money")
    _close(demand, "paid" if pay else "refused")
    text = f"{_first(run.slug)} {'paid' if pay else 'refused to pay'} {who} €{amount}."
    events.record(run, "answered_blackmail", text, target=demand["from"], public=False,
                  data={"paid": pay})  # fmt: skip
    return f"You paid {who} €{amount}." if pay else f"You refused. {who} may talk now."


def on_round(round_no: int) -> None:
    """A demand nobody answered in time runs out."""
    for demand in _demands():
        if demand["status"] == "open" and demand["due"] < round_no:
            _close(demand, "ignored")
            events.append(round_no, "blackmail_ignored", actor=demand["to"], target=demand["from"],
                          public=False, text=f"{_first(demand['to'])} did not pay you. What you "
                          "know is yours to tell, or to keep.")  # fmt: skip


def flags(run: TurnRun) -> set[str]:
    found = {"blackmailed"} if _demand_on(run.slug) else set()
    if any(s["about"] != run.slug and (s["sign"] < 0 or s["secret"])
           for s in _known(run.slug, run.round)):  # fmt: skip
        found.add("knows_something")
    return found


def _how(slug: str, story: dict) -> str:
    if story["told_by"] is None:
        return "you saw it" if story["about"] != slug else "your own secret"
    return f"{_first(story['told_by'])} says so"


def todo(slug: str) -> list[str]:
    """The few stories on a villager's mind: what is asked of them, then secrets, then talk."""
    round_no, lines = world_state.get_int("round", 0), []
    demand = _demand_on(slug)
    if demand:
        lines.append(f"{_first(demand['from'])} demands €{demand['amount']} from you by "
                     f"{village_time.label(demand['due'])} to keep a secret: answer_blackmail, or "
                     "report it to the constable.")  # fmt: skip
    known = [s for s in _known(slug, round_no) if s["about"] != slug or s["secret"]]
    known.sort(key=lambda s: (-s["secret"], -s["weight"], -s["last_round"]))
    told: list[str] = []
    for story in known[:SHOWN]:
        kept = ", a secret" if story["secret"] and story["about"] != slug else ""
        told.append(f"{story['text'].rstrip('.')[:_LONGEST]} ({_how(slug, story)}{kept})")
        if estimate_tokens("; ".join(told)) > _ROOM:
            told.pop()
            break
    if told:
        lines.append(f"What you know about people: {'; '.join(told)}. Tell, keep or use it.")
    return lines


_KNOWS = frozenset({"knows_something"})
TOOLS = (
    ToolDef(confront, tier="situational", minutes=5, needs=_KNOWS, kinds=REGULAR_ONLY),
    ToolDef(blackmail, tier="situational", minutes=5, needs=_KNOWS, kinds=REGULAR_ONLY),
    ToolDef(answer_blackmail, tier="situational", minutes=2, needs=frozenset({"blackmailed"})),
)
