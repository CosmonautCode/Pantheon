"""Pets (plan 39, feature 11; the user's choices of 2026-12-23). Now and then a stray cat or dog
comes off the morning boat and waits at the Harbour for two days. Anyone there may adopt it and give
it a name. A pet goes where its owner goes and lifts their mood a little each hour they are awake
together. When its owner dies it stays at the grave for a day, and then it is a stray again. Moba
starts with a pet fox.

State: ``world_state["pets"]`` [{id, kind, name, owner, place, until}]: ``place`` and ``until``
are for a stray (how long it waits) and for a pet in mourning.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic_ai import RunContext

from app import defaults
from app.foundation.common_service import agents, seeded, village_time
from app.foundation.common_service.models.tools import Refused, ToolDef, TurnRun
from app.foundation.database_service.repositories import bodies, events, world_state

__all__ = ["TOOLS", "adopt_pet", "flags", "load", "name_pet", "on_round", "owned_by", "settle",
           "todo", "where"]  # fmt: skip

_KEY = "pets"
STRAY_CHANCE, MOST_STRAYS = 0.25, 2  # a stray on a boat morning; strays waiting at once
WAITS = 48  # hours a stray waits at the Harbour before it goes back on the boat
MOURNS = 24
KINDS = ("cat", "dog")
MOBA = ("moba", "fox")


def load() -> list[dict[str, Any]]:
    return json.loads(world_state.get(_KEY) or "[]")


def _save(found: list[dict[str, Any]]) -> None:
    world_state.set_value(_KEY, json.dumps(found))


def owned_by(slug: str) -> list[dict[str, Any]]:
    return [p for p in load() if p["owner"] == slug]


def where(pet: dict[str, Any]) -> str | None:
    """Where a pet is now: with its owner, at the grave, or where it waits."""
    if pet["owner"] and not pet.get("until"):
        body = bodies.get(pet["owner"])
        return body.place if body else None
    return pet["place"]


def _say(round_no: int, kind: str, text: str, place: str | None, **data: Any) -> None:
    events.append(round_no, kind, actor="animal", place=place, text=text,
                  data={"reach": "village", **data})  # fmt: skip


def _first_pet(found: list[dict[str, Any]], round_no: int) -> None:
    """Moba's fox, from the start (the user's wish)."""
    slug, kind = MOBA
    if world_state.get("pets_started") or bodies.get(slug) is None:
        return
    world_state.set_value("pets_started", "1")
    found.append({"id": 1, "kind": kind, "name": None, "owner": slug, "place": None, "until": None})


def _stray(found: list[dict[str, Any]], round_no: int, boat_in: bool) -> None:
    waiting = [p for p in found if not p["owner"] and p["place"] == "port"]
    if not boat_in or village_time.hour_of(round_no) != 6 or len(waiting) >= MOST_STRAYS:
        return
    rng = seeded.rng(world_state.get_int("seed", 7), round_no, "stray")
    if rng.random() >= STRAY_CHANCE:
        return
    kind = rng.choice(KINDS)
    found.append({"id": max((p["id"] for p in found), default=0) + 1, "kind": kind, "name": None,
                  "owner": None, "place": "port", "until": round_no + WAITS})  # fmt: skip
    _say(round_no, "stray_arrived", f"A stray {kind} came off the boat and waits at the Harbour.",
         "port", animal=kind)  # fmt: skip


def _time_passes(found: list[dict[str, Any]], round_no: int) -> list[dict[str, Any]]:
    kept = []
    for pet in found:
        owner = bodies.get(pet["owner"]) if pet["owner"] else None
        if owner and owner.is_dead and not pet.get("until"):  # the owner died: to the grave
            pet.update(place="graveyard", until=round_no + MOURNS)
            name = pet["name"] or f"{agents.name_of(owner.slug).split()[0]}'s {pet['kind']}"
            _say(round_no, "pet_mourns", f"{name} lies by {owner.first_name}'s grave and will "
                 "not leave.", "graveyard", animal=pet["kind"])  # fmt: skip
        elif pet.get("until") and round_no >= pet["until"]:
            if pet["owner"]:  # a day of mourning is over: a stray again, where it is
                pet.update(owner=None, until=round_no + WAITS)
            elif pet["place"] == "port":  # nobody took it: it goes back on the boat
                continue
            else:
                pet.update(place="port", until=round_no + WAITS)
        elif owner and owner.status == "awake" and owner.place == where(pet):
            bodies.add_stats(owner.slug, mood=1)  # company
        kept.append(pet)
    return kept


def settle(round_no: int) -> None:
    """Moba's fox is there from the start, before the first hour."""
    if defaults.ANIMALS:
        found = load()
        _first_pet(found, round_no)
        _save(found)


def on_round(round_no: int, boat_in: bool) -> None:
    if not defaults.ANIMALS:
        return
    found = load()
    _first_pet(found, round_no)
    _stray(found, round_no, boat_in)
    _save(_time_passes(found, round_no))


def _clean(name: str) -> str:
    found = " ".join(name.strip().split())[:20]
    if not found or not all(c.isalpha() or c in " -'" for c in found):
        raise Refused("Give it a short name, in letters.")
    return found


async def adopt_pet(ctx: RunContext[TurnRun], name: str) -> str:
    """Take home the stray that waits here, and give it a name.

    Args:
        name: Its name.
    """
    run, found = ctx.deps, load()
    pet = next((p for p in found if not p["owner"] and p["place"] == run.place), None)
    if pet is None:
        raise Refused("There is no stray here.")
    pet.update(owner=run.slug, name=_clean(name), place=None, until=None)
    _save(found)
    who = agents.name_of(run.slug).split()[0]
    events.record(run, "adopted", f"{who} took in a stray {pet['kind']} and named it "
                  f"{pet['name']}.", data={"reach": "village"})  # fmt: skip
    return f"{pet['name']} is yours now, and follows you."


async def name_pet(ctx: RunContext[TurnRun], name: str) -> str:
    """Give your pet a name.

    Args:
        name: Its name.
    """
    run, found = ctx.deps, load()
    pet = next((p for p in found if p["owner"] == run.slug and not p["name"]), None)
    if pet is None:
        raise Refused("Your pet has a name already.")
    pet["name"] = _clean(name)
    _save(found)
    events.record(run, "named_pet", f"{agents.name_of(run.slug).split()[0]} named their "
                  f"{pet['kind']} {pet['name']}.")  # fmt: skip
    return f"Your {pet['kind']} is called {pet['name']}."


def flags(run: TurnRun) -> set[str]:
    if not defaults.ANIMALS:
        return set()
    found = load()
    here = any(not p["owner"] and p["place"] == run.place for p in found)
    unnamed = any(p["owner"] == run.slug and not p["name"] for p in found)
    return ({"stray_here"} if here else set()) | ({"pet_unnamed"} if unnamed else set())


def todo(slug: str) -> list[str]:
    if not defaults.ANIMALS:
        return []
    body, lines = bodies.get(slug), []
    for pet in load():
        if pet["owner"] == slug and not pet["name"]:
            lines.append(f"Your pet {pet['kind']} has no name yet (name_pet).")
        elif not pet["owner"] and body and pet["place"] == body.place:
            lines.append(f"A stray {pet['kind']} waits here, hoping for a home (adopt_pet).")
    return lines[:2]


TOOLS = (
    ToolDef(adopt_pet, tier="situational", needs=frozenset({"stray_here"}), minutes=10),
    ToolDef(name_pet, tier="situational", needs=frozenset({"pet_unnamed"}), minutes=2),
)
