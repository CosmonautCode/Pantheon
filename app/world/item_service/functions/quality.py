"""How well a thing is made (plan 39, feature 9): plain, good or fine, by its maker's crafting
skill. Good sells for a quarter more and fine for 60% more (the user's choice of 2026-12-23), and a
fine gift pleases more."""

from __future__ import annotations

from app.foundation.database_service.repositories import bodies

__all__ = ["FACTOR", "GIFT", "PLAIN", "factor", "label", "of_maker"]

PLAIN = "plain"
FACTOR = {PLAIN: 1.0, "good": 1.25, "fine": 1.6}
GIFT = {PLAIN: "gift", "good": "good_gift", "fine": "fine_gift"}  # the deed it counts as


def of_maker(slug: str) -> str:
    """Crafting 2 makes good things, crafting 3 fine ones."""
    body = bodies.get(slug)
    level = body.skill("crafting") if body else 0
    return "fine" if level >= 3 else "good" if level >= 2 else PLAIN


def factor(quality: str | None) -> float:
    return FACTOR.get(quality or PLAIN, 1.0)


def label(kind: str, quality: str | None) -> str:
    """"fine chair", or just "chair"."""
    name = kind.replace("_", " ")
    return name if (quality or PLAIN) == PLAIN else f"{quality} {name}"
