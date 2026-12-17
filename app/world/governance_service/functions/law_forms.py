"""Every law kind and its settings (doc 34 section 5): the one place that checks them, for
proposals and for starting laws. ``check`` returns clean details or raises ``ValueError``;
``text`` gives a law with no text of its own a plain sentence."""

from __future__ import annotations

from typing import Any

__all__ = ["EVERYONE", "KINDS", "check", "text"]

EVERYONE = "everyone"
# kind: what it does (shown on the New simulation page and in the constitution)
KINDS = {
    "law": "A law in words. With an action (fight, steal ...) doing it is charged.",
    "ban": "A villager, or everyone, may not use an action (at a place, or anywhere).",
    "close_place": "A place is closed.",
    "recipe": "The Workshop can make a new item.",
    "curfew": "Being out of doors between two hours is a crime.",
    "punishment": "Fines and detention are multiplied.",
    "votes_suspended": "No proposals or petitions can be made.",
    "basic_income": "The Treasury pays every villager an amount each morning.",
    "state_jobs": "No private hiring: every workplace is a public job, takings go to the state.",
    "price_cap": "Nobody may sell an item (or a meal) for more than an amount.",
    "wealth_tax": "Cash above a threshold is taxed each morning.",
    "repeal": "Ends a law in force (a proposal only).",
}


def _int(details: dict, key: str, low: int, high: int) -> int:
    try:
        value = int(details.get(key))
    except (TypeError, ValueError) as err:
        raise ValueError(f"{key} must be a number") from err
    if not low <= value <= high:
        raise ValueError(f"{key} must be from {low} to {high}")
    return value


def check(kind: str, details: dict[str, Any] | None) -> dict[str, Any]:
    d = dict(details or {})
    if kind not in KINDS:
        raise ValueError(f"law kinds are: {', '.join(KINDS)}")
    if kind == "ban":
        if not d.get("tool") or not (d.get("villager") or d.get("everyone")):
            raise ValueError("a ban names an action and a villager (or everyone)")
        return {k: v for k, v in {"tool": str(d["tool"]).strip().lower(),
                                  "villager": d.get("villager") or EVERYONE,
                                  "place": d.get("place") or None}.items() if v}  # fmt: skip
    if kind == "close_place" and not d.get("place"):
        raise ValueError("name the place to close")
    if kind == "curfew":
        return {"from": _int(d, "from", 0, 23), "to": _int(d, "to", 0, 23)}
    if kind == "punishment":
        return {"fines": _int(d, "fines", 1, 10), "detention": _int(d, "detention", 1, 10)}
    if kind == "basic_income":
        return {"amount": _int(d, "amount", 1, 50)}
    if kind == "price_cap":
        if not d.get("item"):
            raise ValueError("name the item (or meal)")
        return {"item": str(d["item"]).strip().lower(), "amount": _int(d, "amount", 1, 100)}
    if kind == "wealth_tax":
        return {"threshold": _int(d, "threshold", 0, 10_000), "percent": _int(d, "percent", 1, 50)}
    if kind == "repeal":
        return {"law": _int(d, "law", 1, 1_000_000)}
    return d


def text(kind: str, d: dict[str, Any]) -> str:
    """A plain sentence for a law that came with no text."""
    who = d.get("villager", EVERYONE)
    who = "Nobody may" if who == EVERYONE else f"{who.capitalize()} may not"
    where = f" at the {d['place'].replace('_', ' ')}" if d.get("place") else ""
    sentences = {
        "ban": f"{who} {d.get('tool', '').replace('_', ' ')}{where}.",
        "close_place": f"The {str(d.get('place', '')).replace('_', ' ')} is closed.",
        "curfew": f"Nobody may be out of doors from {d.get('from', 0):02d}:00 to "
                  f"{d.get('to', 0):02d}:00.",
        "punishment": f"Fines are multiplied by {d.get('fines')} and detention by "
                      f"{d.get('detention')}.",
        "votes_suspended": "Votes are suspended by decree: no proposals and no petitions.",
        "basic_income": f"The Treasury pays every villager €{d.get('amount')} each morning.",
        "state_jobs": "There is no private hiring. Every workplace is a public job, paid by the "
                      "state, and the takings go to the Treasury.",
        "price_cap": f"Nobody may sell {d.get('item')} for more than €{d.get('amount')}.",
        "wealth_tax": f"Cash above €{d.get('threshold')} is taxed {d.get('percent')}% each "
                      "morning.",
    }  # fmt: skip
    return sentences.get(kind, "A law of the village.")
