"""Loan requests waiting for the banker (plan 14 E7), kept in ``world_state``."""

from __future__ import annotations

import json

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import world_state
from app.world.economy_service.functions import bank

__all__ = ["approve", "refuse", "request", "requests"]


def requests() -> list[dict]:
    return json.loads(world_state.get("bank_requests") or "[]")


def request(slug: str, amount: int, days: int, round_no: int) -> None:
    bank.check(amount, days)
    found = [r for r in requests() if r["slug"] != slug]
    found.append({"slug": slug, "amount": amount, "days": days, "round": round_no})
    world_state.set_value("bank_requests", json.dumps(found))


def _take_request(slug: str) -> dict:
    found = requests()
    mine = next((r for r in found if r["slug"] == slug), None)
    if mine is None:
        raise Refused("There is no loan request from them.")
    world_state.set_value("bank_requests", json.dumps([r for r in found if r["slug"] != slug]))
    return mine


def approve(slug: str, round_no: int) -> tuple[int, dict]:
    found = _take_request(slug)
    return bank.make_loan(slug, found["amount"], found["days"], round_no), found


def refuse(slug: str) -> dict:
    return _take_request(slug)
