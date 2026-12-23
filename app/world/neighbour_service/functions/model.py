"""Malden, the Free Traders' island, as numbers: its people, food, money and mood, and one day of
its life. Nothing here touches our world, so the same seed always gives the same Malden.

It is a trading republic of about two hundred people, led by an elected Speaker ("governor" in
the code). The Speaker's character decides what those numbers make them do:
greedy (tariffs and demands), proud (never asks, easily hurt), kind (gives and forgives) or
wary (keeps away until you prove yourself).
"""

from __future__ import annotations

from random import Random
from typing import Any

__all__ = ["CHARACTERS", "START_MONEY", "advance", "first", "toward"]

CHARACTERS = ("greedy", "proud", "kind", "wary")
_RULERS = ("Ione Marsh", "Petros Kale", "Thea Lund", "Orrin Vass", "Dimitra Sole", "Ansel Roe",
           "Myrto Fane", "Stavros Reed")  # fmt: skip
_TROUBLES = {
    "storm": ("a storm tore the roofs off their harbour", 5, 250),
    "fire": ("a fire took their granary", 12, 200),
    "blight": ("blight killed half their crop", 15, 50),
}
_FLAGS = ("#7a3b69", "#3f7d4f", "#b0562c", "#4c5fa8")
START_MONEY = 13233  # Malden's cash on day 1 (the user's choice of 2026-12-23)


def _ruler(rng: Random, not_this: str = "") -> dict[str, str]:
    name = rng.choice([n for n in _RULERS if n != not_this])
    return {"name": name, "character": rng.choice(CHARACTERS)}


def first(rng: Random) -> dict[str, Any]:
    """Malden on day 1."""
    return {"id": "malden", "name": "Malden", "full": "Malden Free Traders",
            "flag": rng.choice(_FLAGS), "governor": _ruler(rng),
            "people": rng.randint(180, 240), "food": rng.randint(14, 30),
            "money": START_MONEY, "mood": rng.randint(50, 70),
            "regard": 0, "tariff": 0, "closed_until": 0, "trouble": None, "last_letter": 0,
            "letter": None, "signed": [], "arrivals": 0, "welcomed": 0, "history": []}  # fmt: skip


def toward(value: int, target: int, step: int) -> int:
    """``value`` moved at most ``step`` towards ``target``."""
    return max(target, value - step) if value > target else min(target, value + step)


def advance(state: dict[str, Any], rng: Random, *, winter: bool, trade: int) -> list[str]:
    """One day on the other island, changed in place. ``trade``: the euros our boat traded in the
    last day. Returns what happened there, in words."""
    news, governor = [], state["governor"]
    grown = rng.uniform(0.3, 0.8) if winter else rng.uniform(0.85, 1.35)
    food = state["food"] + grown - 1
    state["money"] = max(0, state["money"] + rng.randint(-40, 45) + min(60, trade // 4))
    if state["trouble"] and state["trouble"]["days"] > 0:
        state["trouble"]["days"] -= 1
    else:
        state["trouble"] = None
        if rng.random() < 0.05:
            kind = rng.choice(sorted(_TROUBLES))
            words, lost_food, lost_money = _TROUBLES[kind]
            food -= lost_food
            state["money"] = max(0, state["money"] - lost_money)
            state["mood"] = max(0, state["mood"] - 18)
            state["trouble"] = {"kind": kind, "words": words, "days": 4, "asked": False}
            news.append(f"News from {state['name']}: {words}.")
    if food < 4 and state["money"] >= 60:  # they buy food while they have money
        food, state["money"] = food + 2, state["money"] - 60
    state["food"] = round(max(0.0, min(45.0, food)), 1)
    wanted = 50 + (12 if state["food"] > 10 else -30 if state["food"] < 3 else -5)
    wanted += 6 if state["money"] > 800 else -10 if state["money"] < 200 else 0
    state["mood"] = toward(state["mood"], wanted, 4)
    state["regard"] = toward(state["regard"], 0, 1 if governor["character"] != "proud" else 0)
    if state["mood"] <= 18:  # they have had enough
        state["governor"] = _ruler(rng, governor["name"])
        state["mood"] = 45
        state["regard"] = round(state["regard"] / 2)
        news.append(f"{state['name']} has thrown out {governor['name']}. "
                    f"{state['governor']['name']} governs now.")  # fmt: skip
    return news
