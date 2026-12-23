"""Each shop has a till of its own (plan 39, feature 9): its takings go in, its stock and wages
come out, and what is left at the end of the day is the profit. While the till is short its keeper
pays out of their own pocket, so a shop is never poorer than its keeper was before there were tills.

State: ``world_state["businesses"]`` {place: {owner, till, price, missed, auction, in, out, days}}.
Under state jobs, and in worlds from before plan 39, there are none.
"""

from __future__ import annotations

import json
from typing import Any

from app import defaults
from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import bodies, town, world_state
from app.foundation.database_service.repositories import jobs as register
from app.world.economy_service.functions import ledger

__all__ = ["KINDS", "PUBLIC", "account", "active", "add", "is_till", "kept_by", "load", "means",
           "payer", "save", "take", "total"]  # fmt: skip

KINDS = ("cafe", "tavern", "market", "press")
PUBLIC = "treasury"  # the owner of a shop nobody has bought
_PREFIX, _KEY = "till:", "businesses"
_NEW = {"owner": PUBLIC, "till": 0, "price": None, "missed": 0, "auction": None, "in": 0, "out": 0,
        "days": []}  # fmt: skip


def active() -> bool:
    return bool(defaults.BUSINESSES) and not town.laws_of("state_jobs")


def load() -> dict[str, dict[str, Any]]:
    saved = json.loads(world_state.get(_KEY) or "{}")
    return {place: {**_NEW, "days": [], **saved.get(place, {})} for place in KINDS}


def save(found: dict[str, dict[str, Any]]) -> None:
    world_state.set_value(_KEY, json.dumps(found))


def account(place: str) -> str:
    return _PREFIX + place


def is_till(name: str) -> bool:
    return name.startswith(_PREFIX)


def kept_by(slug: str) -> str | None:
    """The shop whose till this villager runs, or ``None``."""
    if not active():
        return None
    return next((p for p in KINDS if register.keeper_of(p) == slug), None)


def payer(slug: str) -> str:
    """Who pays for a shopkeeper's stock and staff: the till, else the villager."""
    place = kept_by(slug)
    return account(place) if place else slug


def _keeper(place: str) -> Any:
    slug = register.keeper_of(place)
    return bodies.get(slug) if slug else None


def means(name: str) -> int:
    """What an account can pay now: a till with its keeper's pocket, or a villager's cash."""
    if not is_till(name):
        body = bodies.get(name)
        return body.credits if body else 0
    place = name.removeprefix(_PREFIX)
    body = _keeper(place)
    return load()[place]["till"] + (body.credits if body else 0)


def take(name: str, amount: int, what: str) -> None:
    """Out of the till, and the rest out of the keeper's pocket."""
    place, found = name.removeprefix(_PREFIX), load()
    if means(name) < amount:
        raise Refused(f"{what} costs €{amount} and the till has {found[place]['till']}.")
    from_till = min(amount, found[place]["till"])
    found[place]["till"] -= from_till
    found[place]["out"] += amount
    save(found)
    if amount > from_till:
        ledger.spend(register.keeper_of(place) or "", amount - from_till, what)


def add(name: str, amount: int) -> None:
    place, found = name.removeprefix(_PREFIX), load()
    found[place]["till"] += amount
    found[place]["in"] += amount
    save(found)


def total() -> int:
    return sum(b["till"] for b in load().values())
