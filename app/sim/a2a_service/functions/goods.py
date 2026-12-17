"""Goods in offers: "2 apples, €3" (3 euros) as ``{"apple": 2, "credits": 3}``, and escrow.

Escrowed items stay owned by the giver with ``held_in='escrow'``; escrowed cash is taken
from the giver at once. Settling moves them to the receiver; cancelling gives them back.
"""

from __future__ import annotations

import re

from app.foundation.common_service.models.tools import Refused
from app.foundation.database_service.repositories import items
from app.world.economy_service import get_economy_manager
from app.world.item_service import get_item_manager

__all__ = ["deliver", "describe", "hand_over", "hold", "parse", "release"]

_PART = re.compile(r"^\s*(\d+)?\s*([a-z_ ]+?)\s*$")
# Doc 34, O14: a meal is not a thing to trade; it is bought at the Kettle.
_MEALS = {"meal", "meals", "a meal", "hot meal", "food", "some food", "dinner", "lunch",
          "breakfast", "supper"}  # fmt: skip
_EURO = re.compile(r"\s*(?:[€£]\s*(\d+)|(\d+)\s*(?:€|euros?))\s*")


def parse(text: str | None) -> dict[str, int]:
    found: dict[str, int] = {}
    for chunk in re.split(r",| and ", (text or "").lower()):
        if not chunk.strip() or chunk.strip() in ("nothing", "none"):
            continue
        euro = _EURO.fullmatch(chunk)  # €3, 3€, 3 euros (and the old £3)
        if euro:
            found["credits"] = found.get("credits", 0) + int(euro.group(1) or euro.group(2))
            continue
        match = _PART.match(chunk)
        if not match:
            hint = "Write e.g. '2 apples, €3'."
            raise Refused(f"I do not understand '{chunk.strip()}'. {hint}")
        count, word = int(match.group(1) or 1), match.group(2).strip()
        if word in _MEALS or chunk.strip() in _MEALS:
            raise Refused("Meals are bought at the Kettle with buy_meal (you may treat someone). "
                          "Food is also sold at the Market stall with buy_item. "
                          "To trade food, name it: bread, apple, fish, stew, soup.")  # fmt: skip
        cash_words = (
            "credit", "credits", "cash", "euro", "euros", "pound", "pounds", "money",
        )  # fmt: skip
        kind = "credits" if word in cash_words else get_item_manager().known(word)
        if kind is None:
            raise Refused(f"There is no such thing as '{word}'.")
        if count <= 0:
            raise Refused("Amounts must be at least 1.")
        found[kind] = found.get(kind, 0) + count
    return found


def describe(goods: dict[str, int]) -> str:
    if not goods:
        return "nothing"

    def one(kind: str) -> str:
        return f"an {kind}" if kind[0] in "aeiou" else f"a {kind}"

    def part(kind: str, n: int) -> str:
        if kind == "credits":
            return f"€{n}"
        return f"{n} {kind}" if n > 1 else one(kind)

    return ", ".join(part(k, n) for k, n in goods.items())


def _count(slug: str, kind: str, held_in: str) -> int:
    """In hand; a shop owner's shelf counts too (doc 34, O14)."""
    shelf = items.count(slug, kind, "shop") if held_in == "hand" else 0
    return items.count(slug, kind, held_in) + shelf


def _take(slug: str, kind: str) -> int:
    """One from the hands, else from the shop owner's shelf."""
    found = items.take_one(slug, kind, "hand") or items.take_one(slug, kind, "shop")
    return found if found is not None else get_item_manager().take(slug, kind)


def _check(slug: str, goods: dict[str, int], held_in: str = "hand") -> None:
    for kind, n in goods.items():
        if kind != "credits" and _count(slug, kind, held_in) < n:
            hint = get_item_manager().shelf_hint(slug, kind) if held_in == "hand" else ""
            raise Refused(f"There is not enough {kind} ({n} needed).{hint}")


def hold(slug: str, goods: dict[str, int]) -> None:
    """Put the giver's side into escrow. Refuses if they do not have it."""
    _check(slug, goods)
    if goods.get("credits"):
        get_economy_manager().spend(slug, goods["credits"], "That offer")
    for kind, n in goods.items():
        for _ in range(n if kind != "credits" else 0):
            items.move(_take(slug, kind), slug, "escrow")


def release(slug: str, goods: dict[str, int]) -> None:
    """Give escrowed goods back to their owner."""
    if goods.get("credits"):
        get_economy_manager().earn(slug, goods["credits"])
    for kind, n in goods.items():
        for _ in range(n if kind != "credits" else 0):
            item_id = items.take_one(slug, kind, "escrow")
            if item_id is not None:
                items.move(item_id, slug, "hand")


def deliver(giver: str, receiver: str, goods: dict[str, int]) -> None:
    """Escrowed goods go to the receiver."""
    if goods.get("credits"):
        get_economy_manager().earn(receiver, goods["credits"])
    for kind, n in goods.items():
        for _ in range(n if kind != "credits" else 0):
            item_id = items.take_one(giver, kind, "escrow")
            if item_id is not None:
                items.move(item_id, receiver, "hand")


def hand_over(giver: str, receiver: str, goods: dict[str, int]) -> None:
    """Goods not in escrow move now (the accepting side's part of a trade)."""
    _check(giver, goods)
    if goods.get("credits"):
        get_economy_manager().transfer(giver, receiver, goods["credits"], "That")
    for kind, n in goods.items():
        for _ in range(n if kind != "credits" else 0):
            items.move(_take(giver, kind), receiver, "hand")
