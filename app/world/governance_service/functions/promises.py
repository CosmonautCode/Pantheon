"""Campaign promises the game can check (plan 39, feature 6). A candidate gives up to three. The
winner's are followed: a broken one is told at once, and the rest are counted when the term is over.
Kept and broken promises are public deeds, so they change how honest the governor is thought to be.

State: ``world_state["mandate"]`` {slug, since, promises: [{kind, arg, status}]}.
"""

from __future__ import annotations

import json
import re

from app.foundation.common_service import agents
from app.foundation.database_service.repositories import events, town, world_state
from app.world.construction_service import get_construction_manager
from app.world.governance_service.functions import nation
from app.world.map_service import get_map_manager

__all__ = ["HELP", "begin", "finish", "parse", "say", "watch"]

MOST = 3
HELP = "tax 8 (at most 8%), build library, income 2 (euros a day for all), no curfew, no decree"
_STANDING = {"no_curfew", "no_decree", "tax"}  # broken the moment it is not so
_FILLER = re.compile(r"\b(re)?build(ing)?\b|\b(a|an|the|new|we|will|i)\b")


def _of(part: str) -> dict | None:
    """One promise out of a phrase, or ``None`` when it is nothing the game can check."""
    number = re.search(r"\d+", part)
    if "tax" in part and number:
        return {"kind": "tax", "arg": min(100, int(number.group()))}
    if "income" in part and number:
        return {"kind": "income", "arg": min(50, int(number.group()))}
    if "curfew" in part:
        return {"kind": "no_curfew", "arg": None}
    if "decree" in part or "dictator" in part:
        return {"kind": "no_decree", "arg": None}
    if "build" in part:
        wanted = "_".join(_FILLER.sub(" ", part).split())
        for place in sorted(get_construction_manager().lacking()):
            if place == wanted or place.replace("_", " ") in part:
                return {"kind": "build", "arg": place}
    return None


def parse(text: str) -> list[dict]:
    """What "tax 8; build a library; no curfew" promises, one of each kind."""
    found: dict[str, dict] = {}
    for part in re.split(r"[;,.\n]| and ", (text or "").lower()):
        promise = _of(part)
        if promise:
            found.setdefault(promise["kind"], {**promise, "status": "open"})
    return list(found.values())[:MOST]


def say(promise: dict) -> str:
    arg = promise["arg"]
    return {
        "tax": f"tax of {arg}% or less", "income": f"€{arg} a day for everyone",
        "build": f"a {str(arg).replace('_', ' ')}", "no_curfew": "no curfew",
        "no_decree": "no rule by decree",
    }[promise["kind"]]  # fmt: skip


def _true_now(promise: dict) -> bool:
    kind, arg = promise["kind"], promise["arg"]
    if kind == "tax":
        return int(nation.get()["tax_rate"]) <= arg
    if kind == "income":
        return any(int(law["data"].get("amount", 0)) >= arg for law in town.laws_of("basic_income"))
    if kind == "build":
        return get_map_manager().exists(arg)
    if kind == "no_curfew":
        return not town.laws_of("curfew")
    return nation.get().get("regime", "democracy") != "dictatorship"


def _load() -> dict | None:
    return json.loads(world_state.get("mandate") or "null")


def _save(found: dict | None) -> None:
    world_state.set_value("mandate", json.dumps(found))


def _tell(slug: str, promise: dict, kept: bool, round_no: int) -> None:
    promise["status"] = "kept" if kept else "broken"
    word = "kept" if kept else "broke"
    events.append(round_no, f"promise_{promise['status']}", actor=slug,
                  text=f"Governor {agents.name_of(slug)} {word} an election promise: "
                  f"{say(promise)}.",
                  data={"reach": "village", "public_record": True, "election": True})  # fmt: skip


def begin(slug: str, promises: list[dict], round_no: int) -> None:
    """A governor takes office. The last one's account is closed first."""
    finish(round_no)
    _save({"slug": slug, "since": round_no, "promises": promises} if promises else None)


def watch(round_no: int) -> None:
    """A promise that must hold every day is broken the hour it does not."""
    found = _load()
    if not found:
        return
    if town.holder("mayor") != found["slug"]:  # recalled, dead or gone
        finish(round_no)
        return
    before = json.dumps(found)
    for promise in found["promises"]:
        if promise["status"] != "open" or promise["kind"] not in _STANDING or _true_now(promise):
            continue
        if promise["kind"] == "tax" and round_no - found["since"] < 24:
            continue  # a day to bring the tax down
        _tell(found["slug"], promise, False, round_no)
    if json.dumps(found) != before:
        _save(found)


def finish(round_no: int) -> None:
    """The term is over: every promise still open was kept or was not."""
    found = _load()
    if not found:
        return
    for promise in found["promises"]:
        if promise["status"] == "open":
            _tell(found["slug"], promise, _true_now(promise), round_no)
    _save(None)
