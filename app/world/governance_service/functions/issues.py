"""Issues (plan 39, feature 6): government answers real problems. When a figure passes its limit the
Clerk names the issue, says whom it hurts and offers answers that are real laws. The answer with
most backers is put to the vote in the name of whoever backed it first. One issue at a time.

State: ``world_state["issue"]`` {key, round, hurt, answers, backers, proposal, stage} and
``world_state["issue_over"]``, the hour the last one ended.
"""

from __future__ import annotations

import json

from pydantic_ai import RunContext

from app.foundation.common_service import agents, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, town, world_state
from app.world.economy_service import get_economy_manager
from app.world.governance_service.functions import law_forms, laws, nation, votes

__all__ = ["TOOLS", "back_answer", "current", "flags", "on_round", "set_stage", "still_bad",
           "todo"]  # fmt: skip

NEEDED = 3  # backers that put an answer to the vote at once
WAIT = 12  # hours until the best answer goes to the vote anyway
LASTS, REST = 96, 24  # an issue is dropped after this; hours between two issues
POOR = 150  # a Treasury below this is an issue
_CRIMES = frozenset({"stole", "broke_in", "attacked", "punched", "killed", "arson", "blackmailed"})
_ASKS = {  # issue: (what the Clerk says, the answers: law kind and details)
    "hunger": ("{n} villagers are hungry", (
        ("basic_income", {"amount": 2}), ("price_cap", {"item": "meal", "amount": 2}))),
    "crime": ("there were {n} crimes in a day", (
        ("punishment", {"fines": 2, "detention": 2}), ("curfew", {"from": 22, "to": 5}))),
    "debt": ("{n} villagers owe money to the Treasury", (
        ("basic_income", {"amount": 2}), ("wealth_tax", {"threshold": 150, "percent": 5}))),
    "treasury": ("the Treasury holds only €{n}", (
        ("wealth_tax", {"threshold": 100, "percent": 10}),)),
}  # fmt: skip


def current() -> dict | None:
    return json.loads(world_state.get("issue") or "null")


def _save(found: dict | None) -> None:
    world_state.set_value("issue", json.dumps(found))


def set_stage(stage: int) -> None:
    """How far the pressure has gone: 1 a protest, 2 a strike, 3 an attempt on the governor."""
    if found := current():
        _save({**found, "stage": stage})


def _measure(round_no: int) -> dict[str, tuple[int, list[str]]]:
    """Every figure past its limit: the figure, and whom it hurts."""
    living, found = {b.slug: b for b in bodies.living()}, {}
    many = max(3, len(living) / 4)
    hungry = sorted(s for s, b in living.items() if b.fullness < 25)
    if len(hungry) >= many:
        found["hunger"] = (len(hungry), hungry)
    crimes = [e for e in events.since(round_no - 24, _CRIMES) if e["actor"]]
    if len(crimes) >= 3:
        hurt = {e["data"].get("victim", e["target"]) for e in crimes} & set(living)
        found["crime"] = (len(crimes), sorted(hurt))
    owing = sorted(set(get_economy_manager().upkeep_debts()) & set(living))
    if len(owing) >= many:
        found["debt"] = (len(owing), owing)
    money = get_economy_manager().treasury()
    if money < POOR:
        found["treasury"] = (money, [])
    return found


def still_bad(round_no: int) -> bool:
    found = current()
    return bool(found) and found["key"] in _measure(round_no)


def _answers(key: str) -> list[dict]:
    """The answers not yet law, each with the sentence that would be voted on."""
    return [{"kind": kind, "details": law_forms.check(kind, details),
             "text": law_forms.text(kind, details)}
            for kind, details in _ASKS[key][1] if not town.laws_of(kind)]  # fmt: skip


def _listed(found: dict) -> str:
    return " ".join(f"{i + 1}. {a['text']}" for i, a in enumerate(found["answers"]))


def _name(key: str, figure: int, hurt: list[str], round_no: int) -> None:
    answers = _answers(key)
    if not answers:
        return
    found = {"key": key, "round": round_no, "hurt": hurt, "answers": answers, "proposal": None,
             "backers": {str(i): [] for i in range(len(answers))}, "stage": 0}  # fmt: skip
    _save(found)
    names = ", ".join(agents.name_of(s).split()[0] for s in hurt[:6])
    who = f" It hurts {names} most." if names else ""
    events.append(round_no, "issue_named", actor="clerk", place="town_hall",
                  text=f"The Clerk names an issue: {_ASKS[key][0].format(n=figure)}.{who} What "
                  f"could be done: {_listed(found)} Back one with back_answer.",
                  data={"reach": "village", "issue": key})  # fmt: skip


def _submit(found: dict, index: int, round_no: int) -> None:
    answer, backers = found["answers"][index], found["backers"][str(index)]
    pid = votes.submit(backers[0], answer["kind"], answer["text"], answer["details"], round_no)
    found["proposal"] = pid
    first = agents.name_of(backers[0]).split()[0]
    events.append(round_no, "proposal_submitted", actor=backers[0], place="town_hall",
                  text=f'{first} proposed #{pid}: "{answer["text"]}" ({len(backers)} back it).',
                  data={"reach": "village", "proposal": pid})  # fmt: skip


def _votes_work() -> bool:
    return nation.get().get("regime", "democracy") == "democracy" and not laws.votes_suspended()


async def back_answer(ctx: RunContext[TurnRun], number: int) -> str:
    """Back one answer to the issue the Clerk named. With three backers it goes to the vote.

    Args:
        number: The answer's number.
    """
    run, found = ctx.deps, current()
    if not found or found["proposal"]:
        raise Refused("There is no issue to answer now.")
    if not 1 <= number <= len(found["answers"]):
        raise Refused(f"Choose 1 to {len(found['answers'])}.")
    backers = found["backers"][str(number - 1)]
    backers.append(run.slug)  # the flag offers this tool only to those who back nothing yet
    first, text = agents.name_of(run.slug).split()[0], found["answers"][number - 1]["text"]
    events.record(run, "backed", f'{first} backs: "{text}"', data={"issue": found["key"]})
    if len(backers) >= NEEDED and _votes_work():
        _submit(found, number - 1, run.round)
    _save(found)
    note = " It is put to the vote." if found["proposal"] else ""
    return f"You back it ({len(backers)} so far).{note}"


def _over(found: dict, round_no: int) -> str | None:
    if round_no - found["round"] >= LASTS:
        return "The Clerk closes the issue: nothing more was done about it."
    if round_no - found["round"] >= 6 and not still_bad(round_no):
        return "The Clerk notes that things are better: the issue is closed."
    return None


def on_round(round_no: int) -> None:
    """Name an issue at 09:00, put its best answer to the vote, and close it when it is over."""
    found = current()
    if found is None:
        rested = round_no - world_state.get_int("issue_over", -REST) >= REST
        if village_time.hour_of(round_no) == 9 and rested:
            bad = _measure(round_no)
            key = next((k for k in _ASKS if k in bad), None)
            if key:
                _name(key, *bad[key], round_no)
        return
    text = _over(found, round_no)
    if text:
        _save(None)
        world_state.set_value("issue_over", round_no)
        events.append(round_no, "clerk_notice", actor="clerk", place="town_hall", text=text,
                      data={"reach": "village"})  # fmt: skip
        return
    best = max(found["backers"], key=lambda i: (len(found["backers"][i]), -int(i)))
    waited = round_no - found["round"] >= WAIT and found["backers"][best]
    if found["proposal"] is None and waited and _votes_work():
        _submit(found, int(best), round_no)
        _save(found)


def _may_back(found: dict | None, slug: str) -> bool:
    return bool(found) and not found["proposal"] and (
        not any(slug in backers for backers in found["backers"].values())
    )  # fmt: skip


def flags(run: TurnRun) -> set[str]:
    return {"issue"} if _may_back(current(), run.slug) else set()


def todo(slug: str) -> list[str]:
    """Those it hurts and the governor read about it; the others heard the Clerk."""
    found = current()
    if not found or found["proposal"]:
        return []
    if town.holder("mayor") == slug:
        count = sum(len(b) for b in found["backers"].values())
        return [f"ISSUE: {found['key']}. {count} villagers ask for an answer: {_listed(found)}"]
    if slug in found["hurt"] and _may_back(found, slug):
        return [f"ISSUE that hurts you: {found['key']}. Back an answer (back_answer): "
                f"{_listed(found)}"]  # fmt: skip
    return []


TOOLS = (ToolDef(back_answer, tier="situational", needs=frozenset({"issue"}), minutes=2),)
